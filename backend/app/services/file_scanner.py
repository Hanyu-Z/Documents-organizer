"""
文件系统扫描服务
"""
import os
import fnmatch
from pathlib import Path
from typing import List, Optional, Set, Generator
from datetime import datetime
import logging

from app.core.config import settings
from app.models.schemas import FileInfo, FileType

logger = logging.getLogger(__name__)


class FileScanner:
    """文件扫描器"""

    def __init__(self):
        self.supported_formats = settings.SUPPORTED_FORMATS
        self.system_dirs = settings.SYSTEM_DIRS
        self.project_markers = settings.PROJECT_MARKERS

    def is_system_dir(self, path: str) -> bool:
        """判断是否为系统目录"""
        path_parts = Path(path).parts
        return any(part in self.system_dirs for part in path_parts)

    def is_project_folder(self, path: str) -> bool:
        """判断是否为项目文件夹"""
        try:
            markers = os.listdir(path)
            return any(marker in markers for marker in self.project_markers)
        except (PermissionError, FileNotFoundError):
            return False

    def get_file_type(self, extension: str) -> FileType:
        """根据扩展名判断文件类型"""
        extension = extension.lower()

        doc_types = {'.txt', '.md', '.pdf', '.docx', '.doc', '.rtf'}
        code_types = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h',
                     '.go', '.rs', '.php', '.rb', '.swift', '.kt'}
        data_types = {'.json', '.yaml', '.yml', '.xml', '.csv', '.sql', '.db'}
        image_types = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.bmp', '.webp'}

        if extension in doc_types:
            return FileType.DOCUMENT
        elif extension in code_types:
            return FileType.CODE
        elif extension in data_types:
            return FileType.DATA
        elif extension in image_types:
            return FileType.IMAGE
        else:
            return FileType.OTHER

    def scan_directory(
        self,
        root_path: str,
        recursive: bool = True,
        max_depth: int = 5,
        exclude_patterns: Optional[List[str]] = None,
        progress_callback=None
    ) -> Generator[FileInfo, None, None]:
        """
        扫描目录

        Args:
            root_path: 根目录路径
            recursive: 是否递归扫描
            max_depth: 最大深度
            exclude_patterns: 排除模式列表
            progress_callback: 进度回调函数

        Yields:
            FileInfo: 文件信息
        """
        root_path = os.path.abspath(root_path)

        if not os.path.exists(root_path):
            raise FileNotFoundError(f"目录不存在: {root_path}")

        if not os.path.isdir(root_path):
            raise ValueError(f"路径不是目录: {root_path}")
            
        self.current_root = root_path

        exclude_patterns = exclude_patterns or []
        total_files = 0
        processed_files = 0

        # 首先统计总文件数，同时向外报告正在计数
        logger.info(f"正在统计 {root_path} 中的文件数...")
        for file_path in self._walk_directory(root_path, recursive, max_depth):
            total_files += 1
            if progress_callback and total_files % 10 == 0:
                progress_callback(0, f"正在统计文件... 已找到 {total_files} 个", 0, total_files)

        logger.info(f"统计完成，共计 {total_files} 个支持的文件")
        if progress_callback:
            progress_callback(0, f"统计完成，准备开始扫描 {total_files} 个文件", 0, total_files)

        # 扫描并生成文件信息
        for file_path in self._walk_directory(root_path, recursive, max_depth):
            try:
                # 检查排除模式
                if any(fnmatch.fnmatch(file_path, pattern) for pattern in exclude_patterns):
                    continue

                file_info = self._create_file_info(file_path)
                processed_files += 1

                if progress_callback:
                    progress = processed_files / total_files if total_files > 0 else 0
                    progress_callback(progress, file_path, processed_files, total_files)

                yield file_info

            except (PermissionError, OSError) as e:
                logger.warning(f"无法访问文件 {file_path}: {e}")
                continue
            except Exception as e:
                logger.error(f"处理文件 {file_path} 时出错: {e}")
                continue

    def _walk_directory(
        self,
        root_path: str,
        recursive: bool,
        max_depth: int,
        current_depth: int = 0
    ) -> Generator[str, None, None]:
        """遍历目录生成器"""
        if current_depth >= max_depth:
            return

        try:
            for entry in os.scandir(root_path):
                # 跳过系统目录
                if self.is_system_dir(entry.path):
                    continue

                if entry.is_file():
                    # 只处理支持的文件类型
                    ext = os.path.splitext(entry.name)[1].lower()
                    if ext in self.supported_formats:
                        yield entry.path

                elif entry.is_dir() and recursive:
                    # 检查是否为项目文件夹
                    if self.is_project_folder(entry.path):
                        # 项目文件夹作为一个整体，但仍然扫描内部文件
                        pass

                    yield from self._walk_directory(
                        entry.path, recursive, max_depth, current_depth + 1
                    )

        except (PermissionError, OSError) as e:
            logger.warning(f"无法扫描目录 {root_path}: {e}")

    def _create_file_info(self, file_path: str) -> FileInfo:
        """创建文件信息对象"""
        path_obj = Path(file_path)
        stat = os.stat(file_path)

        # 获取文件扩展名
        extension = path_obj.suffix

        # 获取时间信息
        created_date = datetime.fromtimestamp(stat.st_ctime)
        modified_date = datetime.fromtimestamp(stat.st_mtime)

        # 判断文件类型
        file_type = self.get_file_type(extension)

        # 检查是否在项目文件夹中
        project_path = self._find_project_root(file_path)

        return FileInfo(
            path=file_path,
            name=path_obj.name,
            extension=extension,
            size=stat.st_size,
            created_date=created_date,
            modified_date=modified_date,
            file_type=file_type,
            is_project_folder=bool(project_path),
            project_path=project_path
        )

    def _find_project_root(self, file_path: str) -> Optional[str]:
        """查找文件所在项目的根目录"""
        path = Path(file_path).parent
        
        # 获取当前扫描的根目录
        scan_root = getattr(self, 'current_root', None)
        if scan_root:
            scan_root = Path(scan_root)

        # 向上查找项目标记
        for _ in range(5):  # 最多向上查找5层
            if self.is_project_folder(str(path)):
                return str(path)
                
            # 关键修复：防止越界扫描！如果已经到达了用户选择的扫描根目录，就不应该再往上找了
            if scan_root and path == scan_root:
                break
                
            parent = path.parent
            if parent == path:  # 到达根目录
                break
            
            path = parent

        return None

    def get_project_files(self, project_path: str) -> List[str]:
        """获取项目文件夹中的所有文件"""
        files = []
        try:
            for entry in os.scandir(project_path):
                if entry.is_file():
                    ext = os.path.splitext(entry.name)[1].lower()
                    if ext in self.supported_formats:
                        files.append(entry.path)
        except (PermissionError, OSError) as e:
            logger.warning(f"无法扫描项目目录 {project_path}: {e}")

        return files
