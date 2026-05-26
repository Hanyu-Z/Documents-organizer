"""
聚类服务 - 实现语义+时间+项目包结构的智能聚类
"""
import numpy as np
import os
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import logging

from app.models.schemas import FileInfo, ClusterInfo, UsageType
from app.core.config import settings
from openai import OpenAI

logger = logging.getLogger(__name__)


class ClusterService:
    """聚类服务"""

    def __init__(self):
        self.time_weight = settings.TIME_WEIGHT
        self.semantic_weight = settings.SEMANTIC_WEIGHT
        self.client = OpenAI(
            api_key=settings.ARK_API_KEY,
            base_url=settings.ARK_BASE_URL
        )

    def cluster_files(
        self,
        files: List[FileInfo],
        intent: Optional[str] = None,
        num_clusters: int = 5,
        include_time: bool = True,
        include_projects: bool = True
    ) -> List[ClusterInfo]:
        """
        对文件进行聚类

        Args:
            files: 文件列表
            intent: 用户意图描述
            num_clusters: 聚类数量
            include_time: 是否包含时间因素
            include_projects: 是否保持项目包结构

        Returns:
            聚类结果列表
        """
        if not files:
            return []

        # 如果有项目文件夹，优先按项目分组
        if include_projects:
            project_groups = self._group_by_project(files)
        else:
            project_groups = {"default": files}

        # 对每个组进行聚类
        all_clusters = []

        for project_name, project_files in project_groups.items():
            if len(project_files) < 2:  # 文件太少，单独成组
                cluster = self._create_single_file_cluster(project_files[0], project_name)
                all_clusters.append(cluster)
                continue

            # 计算相似度矩阵
            similarity_matrix = self._compute_similarity_matrix(
                project_files,
                include_time=include_time
            )

            # 执行聚类
            n_clusters = min(num_clusters, len(project_files))
            labels = self._perform_clustering(
                similarity_matrix,
                n_clusters=n_clusters
            )

            # 创建聚类对象
            clusters = self._create_clusters(
                project_files,
                labels,
                project_name
            )

            all_clusters.extend(clusters)

        # 根据用户意图调整聚类（可选）
        if intent:
            all_clusters = self._adjust_by_intent(all_clusters, intent)

        # 对每个聚类进行内部分类（资料/参考/执行/测试）
        all_clusters = self._classify_usage_types(all_clusters)

        return all_clusters

    def _group_by_project(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        """按项目分组文件"""
        groups = {}

        for file in files:
            if file.is_project_folder and file.project_path:
                # 使用项目文件夹名作为组名
                project_name = Path(file.project_path).name
                if project_name not in groups:
                    groups[project_name] = []
                groups[project_name].append(file)
            else:
                # 非项目文件
                if "other" not in groups:
                    groups["other"] = []
                groups["other"].append(file)

        return groups

    def _compute_similarity_matrix(
        self,
        files: List[FileInfo],
        include_time: bool = True
    ) -> np.ndarray:
        """计算文件间的相似度矩阵"""
        n = len(files)

        # 提取向量
        embeddings = []
        for file in files:
            if file.embedding:
                embeddings.append(file.embedding)
            else:
                # 如果没有向量，用零向量
                embeddings.append([0.0] * 2048)

        embeddings = np.array(embeddings)

        # 计算语义相似度（余弦相似度）
        semantic_sim = cosine_similarity(embeddings)

        if not include_time:
            return semantic_sim

        # 计算时间相似度
        time_sim = self._compute_time_similarity(files)

        # 组合相似度
        combined_sim = (
            self.semantic_weight * semantic_sim +
            self.time_weight * time_sim
        )

        return combined_sim

    def _compute_time_similarity(self, files: List[FileInfo]) -> np.ndarray:
        """计算时间相似度矩阵"""
        n = len(files)
        time_sim = np.zeros((n, n))

        # 获取时间戳
        timestamps = []
        for file in files:
            timestamps.append(file.created_date.timestamp())

        timestamps = np.array(timestamps)

        # 计算时间差（归一化到0-1）
        if len(timestamps) > 1:
            time_range = timestamps.max() - timestamps.min()
            if time_range > 0:
                for i in range(n):
                    for j in range(n):
                        time_diff = abs(timestamps[i] - timestamps[j])
                        # 时间越近，相似度越高
                        time_sim[i][j] = 1.0 - (time_diff / time_range)
            else:
                # 所有文件时间相同
                time_sim = np.ones((n, n))
        else:
            time_sim = np.ones((n, n))

        return time_sim

    def _perform_clustering(
        self,
        similarity_matrix: np.ndarray,
        n_clusters: int
    ) -> np.ndarray:
        """执行聚类算法"""
        # 将相似度转换为距离
        distance_matrix = 1.0 - similarity_matrix

        # 使用KMeans聚类
        try:
            kmeans = KMeans(
                n_clusters=n_clusters,
                random_state=42,
                n_init=10
            )
            # 对距离矩阵进行聚类
            labels = kmeans.fit_predict(distance_matrix)
            return labels
        except Exception as e:
            logger.error(f"聚类失败: {e}")
            # 如果聚类失败，返回所有文件在一个聚类中
            return np.zeros(len(similarity_matrix))

    def _create_clusters(
        self,
        files: List[FileInfo],
        labels: np.ndarray,
        group_name: str
    ) -> List[ClusterInfo]:
        """创建聚类对象"""
        clusters = []

        # 按标签分组
        cluster_groups = {}
        for file, label in zip(files, labels):
            if label not in cluster_groups:
                cluster_groups[label] = []
            cluster_groups[label].append(file)

        # 为每个聚类创建对象
        for label, cluster_files in cluster_groups.items():
            cluster_id = f"{group_name}_cluster_{label}"

            # 生成聚类名称
            cluster_name = self._generate_cluster_name(cluster_files, group_name)

            # 生成关键词
            keywords = self._extract_keywords(cluster_files)

            # 计算时间范围
            time_range = self._compute_time_range(cluster_files)

            cluster = ClusterInfo(
                id=cluster_id,
                name=cluster_name,
                files=cluster_files,
                file_count=len(cluster_files),
                created_date=datetime.now(),
                keywords=keywords,
                time_range=time_range
            )

            clusters.append(cluster)

        return clusters

    def _create_single_file_cluster(self, file: FileInfo, group_name: str) -> ClusterInfo:
        """为单个文件创建聚类"""
        return ClusterInfo(
            id=f"{group_name}_single_{file.name}",
            name=file.name,
            files=[file],
            file_count=1,
            created_date=datetime.now(),
            keywords=[],
            time_range={
                "start": file.created_date,
                "end": file.created_date
            }
        )

    def _generate_cluster_name(self, files: List[FileInfo], group_name: str) -> str:
        """生成聚类名称"""
        if len(files) == 1:
            return files[0].name

        # 使用文件名生成聚类名称
        # 尝试找共同前缀
        names = [f.name for f in files]
        common_prefix = os.path.commonprefix(names)

        if common_prefix and len(common_prefix) > 3:
            return common_prefix.rstrip('_-.')

        # 使用第一个文件的标题作为基础
        if files[0].title:
            return files[0].title

        # 使用文件类型
        file_type = files[0].file_type.value
        return f"{group_name}_{file_type}"

    def _extract_keywords(self, files: List[FileInfo]) -> List[str]:
        """从文件中提取关键词"""
        keywords = set()

        for file in files[:5]:  # 只看前5个文件
            # 从文件名中提取
            name_parts = file.name.replace('_', ' ').replace('-', ' ').split()
            keywords.update(name_parts[:3])

            # 从标题中提取
            if file.title:
                title_parts = file.title.split()
                keywords.update(title_parts[:3])

        # 返回前5个关键词
        return list(keywords)[:5]

    def _compute_time_range(self, files: List[FileInfo]) -> Dict[str, datetime]:
        """计算时间范围"""
        if not files:
            return {}

        timestamps = [f.created_date for f in files]
        return {
            "start": min(timestamps),
            "end": max(timestamps)
        }

    def _adjust_by_intent(
        self,
        clusters: List[ClusterInfo],
        intent: str
    ) -> List[ClusterInfo]:
        """根据用户意图调整聚类"""
        try:
            # 为意图创建向量
            response = self.client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=[intent]
            )
            intent_embedding = np.array(response.data[0].embedding)

            # 计算每个聚类与意图的相似度
            cluster_scores = []
            for cluster in clusters:
                # 计算聚类中所有文件的向量平均
                embeddings = []
                for file in cluster.files:
                    if file.embedding:
                        embeddings.append(file.embedding)

                if embeddings:
                    cluster_embedding = np.mean(embeddings, axis=0)
                    similarity = cosine_similarity(
                        [intent_embedding],
                        [cluster_embedding]
                    )[0][0]
                else:
                    similarity = 0.0

                cluster_scores.append((cluster, similarity))

            # 根据相似度重新排序聚类
            cluster_scores.sort(key=lambda x: x[1], reverse=True)

            # 重命名聚类以反映意图相关性
            for i, (cluster, score) in enumerate(cluster_scores):
                if score > 0.7:  # 高相关性
                    cluster.name = f"🎯 {cluster.name}"

            return [c for c, s in cluster_scores]

        except Exception as e:
            logger.error(f"意图调整失败: {e}")
            return clusters

    def _classify_usage_types(self, clusters: List[ClusterInfo]) -> List[ClusterInfo]:
        """
        使用AI对文件进行用途分类（资料/参考/执行/测试）

        Args:
            clusters: 聚类列表

        Returns:
            更新后的聚类列表
        """
        for cluster in clusters:
            sub_categories = {
                "reference": [],  # 参考文件
                "material": [],  # 资料文件
                "executable": [],  # 执行文件
                "test": []  # 测试文件
            }

            for file in cluster.files:
                usage_type = self._classify_file_usage(file)
                sub_categories[usage_type].append(file)
                file.usage_type = usage_type

            cluster.sub_categories = sub_categories

        return clusters

    def _classify_file_usage(self, file: FileInfo) -> str:
        """
        使用AI判断文件的用途类型

        Args:
            file: 文件信息

        Returns:
            用途类型: reference, material, executable, test
        """
        # 基于规则快速判断
        filename_lower = file.name.lower()

        # 测试文件
        test_keywords = ['test', 'spec', 'mock', 'fixture', '__test__']
        if any(keyword in filename_lower for keyword in test_keywords):
            return "test"

        # 参考文件（文档类）
        if file.file_type.value in ['document']:
            if any(keyword in filename_lower for keyword in ['readme', 'doc', 'guide', 'manual']):
                return "reference"
            return "material"

        # 执行文件（代码类）
        if file.file_type.value in ['code']:
            # 主执行文件
            if filename_lower in ['main.py', 'index.js', 'app.py', 'run.py']:
                return "executable"
            # 配置文件
            if any(keyword in filename_lower for keyword in ['config', 'setting', '.env']):
                return "reference"
            return "executable"

        # 数据文件
        if file.file_type.value == 'data':
            return "material"

        # 默认为资料文件
        return "material"
