"""
FastAPI主程序
"""
import asyncio
import os
import platform
import subprocess
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from contextlib import asynccontextmanager
import logging

from app.models.schemas import (
    ScanRequest, ScanResponse, ClusterRequest, ClusterResponse,
    OperationResponse, ClusterInfo
)
from app.services.file_scanner import FileScanner
from app.services.embedding import FileContentService
from app.services.cluster import ClusterService

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 全局状态
scan_progress = {
    "status": "idle",
    "progress": 0.0,
    "total_files": 0,
    "processed_files": 0,
    "current_file": None
}

scanned_files = []
current_clusters = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("启动智能文档聚类系统")
    yield
    logger.info("关闭智能文档聚类系统")


# 创建FastAPI应用
app = FastAPI(
    title="智能文档聚类系统",
    description="基于大模型意图驱动的办公文件动态语义聚类与交互系统",
    version="1.0.0",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化服务（延迟初始化）
file_scanner = FileScanner()
content_service = None
cluster_service = None


def get_content_service():
    """获取内容处理服务（延迟初始化）"""
    global content_service
    if content_service is None:
        from app.services.embedding import FileContentService
        content_service = FileContentService()
    return content_service


def get_cluster_service():
    """获取聚类服务（延迟初始化）"""
    global cluster_service
    if cluster_service is None:
        from app.services.cluster import ClusterService
        cluster_service = ClusterService()
    return cluster_service


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "智能文档聚类系统 API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/api/open")
async def open_file(path: str):
    """
    在系统默认应用中打开文件或文件夹。

    Args:
        path: 文件或文件夹绝对路径
    """
    target = Path(path).expanduser()
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"路径不存在: {target}")

    system = platform.system()
    try:
        if system == "Darwin":
            await asyncio.to_thread(subprocess.run, ["open", str(target)], check=True)
        elif system == "Windows":
            await asyncio.to_thread(os.startfile, str(target))  # type: ignore[attr-defined]
        else:
            await asyncio.to_thread(subprocess.run, ["xdg-open", str(target)], check=True)
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"打开失败: {e}")
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=f"找不到系统命令: {e}")

    return {"success": True, "path": str(target)}


@app.post("/api/reveal")
async def reveal_in_folder(path: str):
    """
    在文件管理器中显示并选中该文件。
    """
    target = Path(path).expanduser()
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"路径不存在: {target}")

    system = platform.system()
    try:
        if system == "Darwin":
            await asyncio.to_thread(
                subprocess.run, ["open", "-R", str(target)], check=True
            )
        elif system == "Windows":
            await asyncio.to_thread(
                subprocess.run, ["explorer", "/select,", str(target)]
            )
        else:
            # Linux 多数文件管理器没有统一的 "reveal" 参数，退而打开父目录
            await asyncio.to_thread(
                subprocess.run, ["xdg-open", str(target.parent)], check=True
            )
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"显示失败: {e}")
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=f"找不到系统命令: {e}")

    return {"success": True, "path": str(target)}


@app.post("/api/native-picker")
async def native_folder_picker():
    """
    调起本机原生「选择文件夹」对话框，返回用户选定的绝对路径。
    """
    system = platform.system()
    
    if system == "Darwin":
        # macOS 使用 osascript
        script = (
            'tell application "System Events" to activate\n'
            'set chosenFolder to choose folder with prompt "请选择要扫描的文件夹"\n'
            'return POSIX path of chosenFolder'
        )

        try:
            result = await asyncio.to_thread(
                subprocess.run,
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=300,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=408, detail="选择超时")
        except FileNotFoundError:
            raise HTTPException(status_code=500, detail="找不到 osascript 命令")

        if result.returncode != 0:
            stderr = (result.stderr or "").strip()
            if "User canceled" in stderr or "-128" in stderr:
                return {"canceled": True, "path": None}
            raise HTTPException(status_code=500, detail=stderr or "未知错误")

        path = result.stdout.strip().rstrip("/") or "/"
        return {"canceled": False, "path": path}
        
    elif system == "Windows":
        # Windows 使用 tkinter
        try:
            def ask_directory():
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes('-topmost', True)
                path = filedialog.askdirectory(title="请选择要扫描的文件夹")
                root.destroy()
                return path

            path = await asyncio.to_thread(ask_directory)
            if not path:
                return {"canceled": True, "path": None}
            return {"canceled": False, "path": path}
        except Exception as e:
            logger.error(f"Windows 选择器失败: {e}")
            raise HTTPException(status_code=500, detail=f"打开选择器失败: {str(e)}")
            
    else:
        raise HTTPException(
            status_code=400,
            detail=f"原生选择器目前仅支持 macOS 和 Windows，当前系统: {system}"
        )



@app.get("/api/browse")
async def browse_directory(path: str | None = None):
    """
    列出指定目录下的子文件夹，用于前端交互式选择。

    Args:
        path: 要浏览的目录绝对路径。为空时返回用户主目录。

    Returns:
        {
            "path": 当前目录的绝对路径,
            "parent": 父目录路径（根目录时为 None）,
            "dirs": [{"name": "文件夹名", "path": "绝对路径"}, ...]
        }
    """
    try:
        target = Path(path).expanduser().resolve() if path else Path.home()

        if not target.exists():
            raise HTTPException(status_code=404, detail=f"路径不存在: {target}")
        if not target.is_dir():
            raise HTTPException(status_code=400, detail=f"不是目录: {target}")

        dirs = []
        try:
            for entry in sorted(target.iterdir(), key=lambda p: p.name.lower()):
                if entry.name.startswith("."):
                    continue
                try:
                    if entry.is_dir():
                        dirs.append({"name": entry.name, "path": str(entry)})
                except (PermissionError, OSError):
                    continue
        except PermissionError:
            raise HTTPException(status_code=403, detail=f"无权访问: {target}")

        parent = str(target.parent) if target.parent != target else None

        return {
            "path": str(target),
            "parent": parent,
            "dirs": dirs,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"浏览目录失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/scan/start", response_model=ScanResponse)
async def start_scan(request: ScanRequest, background_tasks: BackgroundTasks):
    """
    开始扫描文件系统

    Args:
        request: 扫描请求
        background_tasks: 后台任务

    Returns:
        扫描响应
    """
    global scan_progress, scanned_files

    # 检查是否已有扫描任务
    if scan_progress["status"] == "scanning":
        return ScanResponse(
            status="error",
            message="已有扫描任务正在进行",
            progress=scan_progress["progress"]
        )

    # 重置状态
    scan_progress = {
        "status": "scanning",
        "progress": 0.0,
        "total_files": 0,
        "processed_files": 0,
        "current_file": None
    }
    scanned_files = []

    # 添加后台任务
    background_tasks.add_task(
        perform_scan,
        request.path,
        request.recursive,
        request.max_depth,
        request.exclude_patterns
    )

    return ScanResponse(
        status="started",
        message="扫描任务已启动",
        progress=0.0
    )


async def perform_scan(
    root_path: str,
    recursive: bool,
    max_depth: int,
    exclude_patterns: list
):
    """
    执行文件扫描

    Args:
        root_path: 根路径
        recursive: 是否递归
        max_depth: 最大深度
        exclude_patterns: 排除模式
    """
    global scan_progress, scanned_files

    try:
        def progress_callback(progress, current_file, processed, total):
            scan_progress.update({
                "progress": progress,
                "current_file": current_file,
                "processed_files": processed,
                "total_files": total
            })
            logger.info(f"扫描进度: {progress:.1%} - {current_file}")

        # 扫描文件
        files = []
        for file_info in file_scanner.scan_directory(
            root_path=root_path,
            recursive=recursive,
            max_depth=max_depth,
            exclude_patterns=exclude_patterns,
            progress_callback=progress_callback
        ):
            files.append(file_info)
            scanned_files.append(file_info)

        scan_progress["status"] = "completed"
        scan_progress["progress"] = 1.0

        logger.info(f"扫描完成，共找到 {len(files)} 个文件")

    except Exception as e:
        logger.error(f"扫描失败: {e}")
        scan_progress["status"] = "error"
        scan_progress["message"] = str(e)


@app.get("/api/scan/progress", response_model=ScanResponse)
async def get_scan_progress():
    """
    获取扫描进度

    Returns:
        扫描进度响应
    """
    return ScanResponse(
        status=scan_progress["status"],
        message=scan_progress.get("message", ""),
        total_files=scan_progress["total_files"],
        processed_files=scan_progress["processed_files"],
        current_file=scan_progress["current_file"],
        progress=scan_progress["progress"]
    )


@app.post("/api/cluster", response_model=ClusterResponse)
async def create_clusters(request: ClusterRequest):
    """
    创建文件聚类

    Args:
        request: 聚类请求

    Returns:
        聚类响应
    """
    global scanned_files

    if not scanned_files:
        raise HTTPException(
            status_code=400,
            detail="没有可用的文件，请先执行扫描"
        )

    try:
        import time
        start_time = time.time()

        # 处理文件内容（如果还没有处理）
        logger.info(f"开始处理 {len(scanned_files)} 个文件...")

        # 获取服务实例
        service = get_content_service()
        cluster_svc = get_cluster_service()

        # 批量处理文件
        processed_files = service.process_files_batch(scanned_files)

        # 执行聚类
        logger.info("开始聚类分析...")
        clusters = cluster_svc.cluster_files(
            files=processed_files,
            intents=request.intents,
            num_clusters=request.num_clusters,
            include_time=request.include_time,
            include_projects=request.include_projects
        )

        global current_clusters
        current_clusters = clusters
        processing_time = time.time() - start_time

        return ClusterResponse(
            status="success",
            clusters=clusters,
            total_files=len(processed_files),
            processing_time=processing_time
        )

    except Exception as e:
        logger.error(f"聚类失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/files", response_model=OperationResponse)
async def get_files():
    """
    获取已扫描的文件列表

    Returns:
        文件列表响应
    """
    global scanned_files

    files_data = []
    for file_info in scanned_files:
        files_data.append({
            "path": file_info.path,
            "name": file_info.name,
            "extension": file_info.extension,
            "size": file_info.size,
            "created_date": file_info.created_date.isoformat(),
            "file_type": file_info.file_type.value
        })

    return OperationResponse(
        success=True,
        message=f"获取 {len(files_data)} 个文件信息",
        data={"files": files_data}
    )


class RenameRequest(BaseModel):
    new_name: str


@app.post("/api/cluster/{cluster_id}/rename", response_model=OperationResponse)
async def rename_cluster(cluster_id: str, request: RenameRequest):
    """
    重命名聚类

    Args:
        cluster_id: 聚类ID
        request: 重命名请求
    """
    global current_clusters
    
    for cluster in current_clusters:
        if cluster.id == cluster_id:
            old_name = cluster.name
            cluster.name = request.new_name
            return OperationResponse(
                success=True,
                message=f"聚类 {old_name} 已重命名为 {request.new_name}"
            )
            
    return OperationResponse(
        success=False,
        message=f"未找到ID为 {cluster_id} 的聚类"
    )


@app.post("/api/cluster/{cluster_id}/export", response_model=OperationResponse)
async def export_cluster(cluster_id: str):
    """
    导出聚类为ZIP文件

    Args:
        cluster_id: 聚类ID
    """
    global current_clusters
    import zipfile
    import tempfile
    from datetime import datetime

    target_cluster = None
    for cluster in current_clusters:
        if cluster.id == cluster_id:
            target_cluster = cluster
            break
            
    if not target_cluster:
        raise HTTPException(status_code=404, detail=f"未找到聚类: {cluster_id}")

    try:
        # 创建临时目录
        export_dir = Path(tempfile.gettempdir()) / "doc_organizer_export"
        export_dir.mkdir(exist_ok=True)
        
        # 清理非法字符作为文件名
        safe_name = "".join([c for c in target_cluster.name if c.isalnum() or c in (' ', '-', '_')]).strip()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_filename = f"{safe_name}_{timestamp}.zip"
        zip_path = export_dir / zip_filename
        
        with zipfile.ZipFile(zip_path, 'w') as zf:
            for file_info in target_cluster.files:
                file_path = Path(file_info.path)
                if file_path.exists():
                    # 在ZIP中保持文件名
                    zf.write(file_path, arcname=file_path.name)
        
        # 自动打开文件夹并选中该 ZIP
        system = platform.system()
        try:
            if system == "Windows":
                subprocess.run(["explorer", "/select,", str(zip_path)])
            elif system == "Darwin":
                subprocess.run(["open", "-R", str(zip_path)])
        except:
            pass # 忽略打开失败的情况
        
        return OperationResponse(
            success=True,
            message=f"聚类 {target_cluster.name} 已导出到: {zip_path}",
            data={"path": str(zip_path)}
        )
    except Exception as e:
        logger.error(f"导出失败: {e}")
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    logger.error(f"未处理的异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
