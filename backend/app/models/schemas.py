"""
数据模型定义
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class FileType(str, Enum):
    """文件类型"""
    DOCUMENT = "document"  # 文档类
    CODE = "code"  # 代码类
    DATA = "data"  # 数据类
    IMAGE = "image"  # 图片类
    OTHER = "other"  # 其他


class UsageType(str, Enum):
    """用途分类（AI分析）"""
    REFERENCE = "reference"  # 参考文件
    MATERIAL = "material"  # 资料文件
    EXECUTABLE = "executable"  # 执行文件
    TEST = "test"  # 测试文件


class FileInfo(BaseModel):
    """文件信息"""
    path: str
    name: str
    extension: str
    size: int
    created_date: datetime
    modified_date: datetime
    file_type: FileType

    # 提取的内容
    title: Optional[str] = None
    description: Optional[str] = None
    content_preview: Optional[str] = None

    # 向量相关
    embedding: Optional[List[float]] = None

    # 分类相关
    usage_type: Optional[UsageType] = None

    # 项目相关
    is_project_folder: bool = False
    project_path: Optional[str] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ClusterInfo(BaseModel):
    """聚类信息"""
    id: str
    name: str
    description: Optional[str] = None
    files: List[FileInfo]
    file_count: int
    created_date: datetime

    # 聚类特征
    keywords: List[str] = []
    time_range: Dict[str, datetime] = {}
    
    # 调试信息
    debug_log: List[str] = []

    # 子分类
    sub_categories: Dict[str, List[FileInfo]] = {}


class ScanRequest(BaseModel):
    """扫描请求"""
    path: str
    recursive: bool = True
    max_depth: int = 5
    exclude_patterns: List[str] = []


class ScanResponse(BaseModel):
    """扫描响应"""
    status: str
    message: str
    total_files: int = 0
    processed_files: int = 0
    current_file: Optional[str] = None
    progress: float = 0.0


class ClusterRequest(BaseModel):
    """聚类请求"""
    intents: Optional[List[str]] = None  # 用户意图描述（多选，可为空）
    num_clusters: Optional[int] = None  # 不指定时由后端自动决定
    include_time: bool = True
    include_projects: bool = True


class ClusterResponse(BaseModel):
    """聚类响应"""
    status: str
    clusters: List[ClusterInfo]
    total_files: int
    processing_time: float


class OperationResponse(BaseModel):
    """操作响应"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
