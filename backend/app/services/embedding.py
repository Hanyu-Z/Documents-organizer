"""
文件内容提取和向量化服务
"""
import os
from typing import List, Optional, Dict
from pathlib import Path
import logging
from openai import OpenAI

from app.core.config import settings
from app.models.schemas import FileInfo

logger = logging.getLogger(__name__)


class ContentExtractor:
    """文件内容提取器"""

    @staticmethod
    def extract_title(file_path: str, content: str = None) -> Optional[str]:
        """
        从文件中提取标题

        Args:
            file_path: 文件路径
            content: 文件内容（如果已读取）

        Returns:
            标题字符串
        """
        filename = Path(file_path).stem

        # 如果有内容，尝试从内容中提取标题
        if content:
            # Markdown标题
            for line in content.split('\n')[:10]:
                line = line.strip()
                if line.startswith('# '):
                    return line[2:].strip()

            # HTML标题
            if '<title>' in content.lower():
                import re
                match = re.search(r'<title>(.*?)</title>', content, re.IGNORECASE)
                if match:
                    return match.group(1).strip()

        # 返回文件名作为标题
        return filename

    @staticmethod
    def extract_description(file_path: str, content: str = None) -> Optional[str]:
        """
        Extract description or summary from file content in English.
        """
        if not content:
            return None

        lines = content.split('\n')

        # Keywords for identifying summaries in English academic/technical docs
        summary_keywords = ['abstract', 'summary', 'introduction', 'description', 'highlights', 'goals', 'overview']
        
        for i, line in enumerate(lines[:20]):
            line = line.strip().lower()
            if line.startswith('#'):
                line = line.lstrip('#').strip()
            
            if any(keyword in line for keyword in summary_keywords):
                desc_lines = []
                for j in range(i + 1, min(i + 6, len(lines))):
                    desc_line = lines[j].strip()
                    if desc_line and not desc_line.startswith('#'):
                        desc_lines.append(desc_line)
                    elif desc_line.startswith('#'):
                        break
                if desc_lines:
                    return ' '.join(desc_lines)

        first_lines = [line.strip() for line in lines[:5] if line.strip() and not line.startswith('#')]
        if first_lines:
            return ' '.join(first_lines)[:200]

        return None

    @staticmethod
    def extract_content_preview(file_path: str, max_length: int = 500) -> Optional[str]:
        """
        提取文件内容预览

        Args:
            file_path: 文件路径
            max_length: 最大长度

        Returns:
            内容预览字符串
        """
        ext = Path(file_path).suffix.lower()

        try:
            if ext == '.txt' or ext == '.md':
                return ContentExtractor._extract_text(file_path, max_length)

            elif ext == '.pdf':
                return ContentExtractor._extract_pdf(file_path, max_length)

            elif ext in ['.docx', '.doc']:
                return ContentExtractor._extract_docx(file_path, max_length)

            elif ext in ['.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h']:
                return ContentExtractor._extract_code(file_path, max_length)

            elif ext in ['.json', '.yaml', '.yml', '.xml']:
                return ContentExtractor._extract_data(file_path, max_length)

            else:
                # 对于图片等二进制文件，返回文件名
                return Path(file_path).name

        except Exception as e:
            logger.warning(f"提取文件内容失败 {file_path}: {e}")
            return None

    @staticmethod
    def _extract_text(file_path: str, max_length: int) -> str:
        """提取文本文件内容"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read(max_length)
                return content
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read(max_length)
                    return content
            except:
                return Path(file_path).name

    @staticmethod
    def _extract_pdf(file_path: str, max_length: int) -> str:
        """提取PDF文件内容"""
        try:
            import pypdf
            with open(file_path, 'rb') as f:
                reader = pypdf.PdfReader(f)
                text = ""
                for page in reader.pages[:3]:  # 只读前3页
                    text += page.extract_text() + "\n"
                return text[:max_length]
        except Exception as e:
            logger.warning(f"PDF解析失败 {file_path}: {e}")
            return Path(file_path).name

    @staticmethod
    def _extract_docx(file_path: str, max_length: int) -> str:
        """提取Word文件内容"""
        try:
            from docx import Document
            doc = Document(file_path)
            text = ""
            for para in doc.paragraphs[:20]:  # 只读前20段
                text += para.text + "\n"
            return text[:max_length]
        except Exception as e:
            logger.warning(f"DOCX解析失败 {file_path}: {e}")
            return Path(file_path).name

    @staticmethod
    def _extract_code(file_path: str, max_length: int) -> str:
        """提取代码文件内容"""
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            # 提取注释部分
            comments = []
            for line in lines[:50]:
                line = line.strip()
                if line.startswith('#') or line.startswith('//') or line.startswith('/*'):
                    comments.append(line)
                elif line.startswith('*'):
                    comments.append(line)
                elif comments:  # 已经有注释，遇到非注释行停止
                    break
            if comments:
                return '\n'.join(comments)[:max_length]
            # 如果没有注释，返回前几行
            return ''.join(lines[:5])[:max_length]

    @staticmethod
    def _extract_data(file_path: str, max_length: int) -> str:
        """提取数据文件内容"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read(max_length)


class EmbeddingService:
    """向量化服务"""

    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()
        if self.provider == "gemini":
            self.client = OpenAI(
                api_key=settings.GEMINI_API_KEY,
                base_url=settings.GEMINI_BASE_URL
            )
            self.model = settings.GEMINI_EMBEDDING_MODEL
            logger.info("Initialized EmbeddingService with Gemini Provider")
        else:
            self.client = OpenAI(
                api_key=settings.ARK_API_KEY,
                base_url=settings.ARK_BASE_URL
            )
            self.model = settings.ARK_EMBEDDING_MODEL
            logger.info("Initialized EmbeddingService with Volcengine Provider")
            
        self.batch_size = settings.BATCH_SIZE

    def create_embedding(self, text: str) -> List[float]:
        """
        为单个文本创建向量

        Args:
            text: 输入文本

        Returns:
            向量列表
        """
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"创建向量失败: {e}")
            raise

    def create_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        批量创建向量

        Args:
            texts: 文本列表

        Returns:
            向量列表的列表
        """
        embeddings = []

        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            try:
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )
                batch_embeddings = [item.embedding for item in response.data]
                embeddings.extend(batch_embeddings)

                logger.info(f"已处理 {i + len(batch)}/{len(texts)} 个文本")

            except Exception as e:
                logger.error(f"批量创建向量失败: {e}")
                # 失败时用零向量填充
                embeddings.extend([[0.0] * 2048] * len(batch))

        return embeddings

    def create_file_embedding(self, file_info: FileInfo) -> FileInfo:
        """
        Create embedding for a file using raw semantic content.
        """
        text_parts = []
        text_parts.append(file_info.name)
        if file_info.title:
            text_parts.append(file_info.title)
        if file_info.description:
            # Boost weight by repeating
            text_parts.append(f"{file_info.description} {file_info.description}")
        if file_info.content_preview:
            text_parts.append(file_info.content_preview)
        
        combined_text = " ".join(text_parts)
        embedding = self.create_embedding(combined_text)
        file_info.embedding = embedding
        return file_info

    def create_file_embeddings_batch(self, file_infos: List[FileInfo]) -> List[FileInfo]:
        """
        Create embeddings for multiple files using raw semantic content.
        """
        texts = []
        for file_info in file_infos:
            text_parts = []
            text_parts.append(file_info.name)
            if file_info.title:
                text_parts.append(file_info.title)
            if file_info.description:
                # Weight description higher
                text_parts.append(f"{file_info.description} {file_info.description}")
            if file_info.content_preview:
                # Weight content higher
                text_parts.append(file_info.content_preview)
            
            combined_text = " ".join(text_parts)
            texts.append(combined_text)

        embeddings = self.create_embeddings_batch(texts)

        for file_info, embedding in zip(file_infos, embeddings):
            file_info.embedding = embedding

        return file_infos


class FileContentService:
    """文件内容处理服务"""

    def __init__(self):
        self.extractor = ContentExtractor()
        self.embedding_service = EmbeddingService()

    def process_file(self, file_info: FileInfo) -> FileInfo:
        """
        处理单个文件：提取内容和创建向量

        Args:
            file_info: 文件信息对象

        Returns:
            处理后的文件信息对象
        """
        # 提取内容预览
        content_preview = self.extractor.extract_content_preview(
            file_info.path,
            max_length=500
        )
        file_info.content_preview = content_preview

        # 提取标题
        file_info.title = self.extractor.extract_title(
            file_info.path,
            content_preview
        )

        # 提取描述
        file_info.description = self.extractor.extract_description(
            file_info.path,
            content_preview
        )

        # 创建向量
        file_info = self.embedding_service.create_file_embedding(file_info)

        return file_info

    def process_files_batch(self, file_infos: List[FileInfo]) -> List[FileInfo]:
        """
        批量处理文件

        Args:
            file_infos: 文件信息列表

        Returns:
            处理后的文件信息列表
        """
        # 先提取内容
        for file_info in file_infos:
            content_preview = self.extractor.extract_content_preview(
                file_info.path,
                max_length=500
            )
            file_info.content_preview = content_preview

            file_info.title = self.extractor.extract_title(
                file_info.path,
                content_preview
            )

            file_info.description = self.extractor.extract_description(
                file_info.path,
                content_preview
            )

        # 批量创建向量
        file_infos = self.embedding_service.create_file_embeddings_batch(file_infos)

        return file_infos
