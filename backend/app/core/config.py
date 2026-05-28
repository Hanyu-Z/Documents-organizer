"""
智能文档聚类系统 - 后端配置
"""
from pydantic_settings import BaseSettings
from typing import Optional, ClassVar, Set


class Settings(BaseSettings):
    """系统配置"""

    # API 提供商配置 (可选: 'volcengine', 'gemini')
    LLM_PROVIDER: str = ""

    # Volcengine (Doubao) 配置
    ARK_API_KEY: str = ""
    ARK_BASE_URL: str = "https://ark.cn-beijing.volces.com/api/v3"
    ARK_EMBEDDING_MODEL: str = "doubao-embedding-large-text-250515"
    ARK_CHAT_MODEL: str = "doubao-1-5-pro-32k-250115"

    # Google Gemini 配置
    GEMINI_API_KEY: str = ""
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-2"
    GEMINI_CHAT_MODEL: str = "gemini-flash-latest"

    # 系统配置
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    BATCH_SIZE: int = 10  # 批量处理文件数量
    MAX_FILES: int = 1000  # 最大处理文件数

    # 聚类配置
    DEFAULT_CLUSTERS: int = 5  # 默认聚类数量
    TIME_WEIGHT: float = 0.1   # 时间相似度权重（仅作为辅助）
    SEMANTIC_WEIGHT: float = 0.9  # 语义相似度权重（聚类主导因素）

    # 文件类型配置
    SUPPORTED_FORMATS: ClassVar[Set[str]] = {
        '.txt', '.md', '.pdf', '.docx', '.doc',
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h',
        '.json', '.yaml', '.yml', '.xml', '.csv',
        '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp'
    }

    # 系统目录排除
    SYSTEM_DIRS: ClassVar[Set[str]] = {
        '/System', '/Library', '/Applications', '/usr', '/bin', '/sbin',
        '/etc', '/var', '/tmp', 'private', '.Spotlight-V100', '.Trashes',
        '.fseventsd', '.DocumentRevisions-V100', '.PKInstallSandboxManager',
        'node_modules', '.venv', 'venv', '__pycache__', '.git', '.svn',
        '.DS_Store', '.localized'
    }

    # 项目文件夹识别
    PROJECT_MARKERS: ClassVar[Set[str]] = {
        '.git', 'package.json', 'requirements.txt', 'setup.py',
        'pom.xml', 'Cargo.toml', 'go.mod', 'Makefile'
    }

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def CHAT_MODEL(self) -> str:
        return self.GEMINI_CHAT_MODEL if self.LLM_PROVIDER.lower() == "gemini" else self.ARK_CHAT_MODEL

    @property
    def EMBEDDING_MODEL(self) -> str:
        return self.GEMINI_EMBEDDING_MODEL if self.LLM_PROVIDER.lower() == "gemini" else self.ARK_EMBEDDING_MODEL


settings = Settings()
