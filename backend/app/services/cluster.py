"""
聚类服务 - 实现语义+时间+项目包结构的智能聚类
"""
import numpy as np
import os
import json
import re
from collections import Counter
from pathlib import Path
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import silhouette_score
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
        intents: Optional[List[str]] = None,
        num_clusters: Optional[int] = None,
        include_time: bool = True,
        include_projects: bool = True
    ) -> List[ClusterInfo]:
        """
        对文件进行聚类

        Args:
            files: 文件列表
            intents: 用户意图描述列表（可多选，可为空）
            num_clusters: 聚类数量，None 时由轮廓系数自动选择
            include_time: 是否包含时间因素
            include_projects: 是否保持项目包结构

        Returns:
            聚类结果列表
        """
        if not files:
            return []

        # 标准化 intents
        intents = [s.strip() for s in (intents or []) if s and s.strip()]

        # 如果有项目文件夹，优先按项目分组
        if include_projects:
            project_groups = self._group_by_project(files)
        else:
            project_groups = {"default": files}

        # 对每个组进行聚类
        all_clusters = []

        for project_name, project_files in project_groups.items():
            # 如果是项目文件夹，则直接全部划为一个聚类，不再拆分
            if project_name != "other" and include_projects:
                labels = np.zeros(len(project_files))
                clusters = self._create_clusters(project_files, labels, project_name)
                for c in clusters:
                    c.name = f"📁 项目：{project_name}"
                    # 避免被后续的意图调整改掉名字
                    c.keywords = ["项目源码", "工程目录"]
                all_clusters.extend(clusters)
                continue

            if len(project_files) < 2:  # 文件太少，单独成组
                cluster = self._create_single_file_cluster(project_files[0], "other")
                all_clusters.append(cluster)
                continue

            # 计算相似度矩阵
            similarity_matrix = self._compute_similarity_matrix(
                project_files,
                include_time=include_time
            )

            # 决定聚类数量：用户指定优先，否则用轮廓系数自动选
            if num_clusters is not None and num_clusters > 0:
                n_clusters = min(num_clusters, len(project_files))
            else:
                n_clusters = self._choose_k(similarity_matrix, len(project_files))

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

        # 只挑选非项目文件夹的普通聚类送去 LLM 命名
        normal_clusters = [c for c in all_clusters if not c.name.startswith("📁 项目：")]
        
        # 用 LLM 为普通聚类生成抽象主题名（覆盖启发式名称）
        self._name_clusters_with_llm(normal_clusters, intents)

        # 根据用户意图调整聚类（多意图融合为单向量）
        if intents:
            all_clusters = self._adjust_by_intent(all_clusters, intents)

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

    def _choose_k(self, similarity_matrix: np.ndarray, n_samples: int) -> int:
        """
        通过轮廓系数自动选择最优聚类数。

        - 候选 K 范围: [2, min(10, n // 2)]
        - 用 1 - similarity 作为预计算距离矩阵, silhouette_score 用 'precomputed'
        - 找不到有效 K 时退回到 max(2, round(sqrt(n/2)))
        """
        if n_samples < 4:
            return min(2, n_samples)

        distance_matrix = 1.0 - similarity_matrix
        np.fill_diagonal(distance_matrix, 0.0)
        distance_matrix = np.clip(distance_matrix, 0.0, None)

        max_k = min(10, n_samples // 2)
        if max_k < 2:
            return 2

        best_k = 2
        best_score = -1.0

        for k in range(2, max_k + 1):
            try:
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                labels = kmeans.fit_predict(distance_matrix)
                if len(set(labels)) < 2:
                    continue
                score = silhouette_score(distance_matrix, labels, metric="precomputed")
                if score > best_score:
                    best_score = score
                    best_k = k
            except Exception as e:
                logger.warning(f"评估 K={k} 失败: {e}")

        logger.info(f"自动选定聚类数 K={best_k}（轮廓系数={best_score:.3f}, n={n_samples}）")
        return best_k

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

    def _name_clusters_with_llm(
        self,
        clusters: List[ClusterInfo],
        intents: List[str]
    ) -> None:
        """
        用 LLM 为每个聚类同时生成抽象主题名 + 关键词，原地写入 cluster.name / cluster.keywords。
        采用单次批量调用：让模型同时看到所有聚类，名称之间互相区分。
        优先使用文件标题/摘要/内容预览作为命名依据，文件名作为辅助。
        失败时退回到关键词启发式。
        """
        if not clusters:
            return

        # 构造每个聚类的描述（取每个聚类前 6 个文件，附带标题、摘要、内容预览片段）
        cluster_blocks = []
        for idx, c in enumerate(clusters):
            sample_files = c.files[:6]
            lines = []
            for f in sample_files:
                # 优先使用提取出来的标题/摘要，最后才是文件名
                bits = []
                if f.title and f.title.strip() and f.title.strip() != f.name:
                    bits.append(f"标题《{f.title.strip()}》")
                if f.description and f.description.strip():
                    desc = f.description.strip()[:80]
                    bits.append(f"摘要「{desc}」")
                if f.content_preview and not bits:
                    preview = f.content_preview.strip()[:120]
                    if preview:
                        bits.append(f"片段「{preview}」")
                hint = "；".join(bits) if bits else "（无内容预览）"
                lines.append(f"  - 文件名：{f.name}｜{hint}")
            cluster_blocks.append(
                f"聚类#{idx}（共 {c.file_count} 个文件）：\n" + "\n".join(lines)
            )

        intent_hint = ""
        if intents:
            intent_hint = (
                f"\n用户当前的整理意图：{'；'.join(intents)}\n"
                "请优先选择能呼应这些意图的命名角度。\n"
            )

        prompt = (
            "你是文档组织助手。下面是若干个由聚类算法分出的文档组，"
            "每个文件给出了文件名、标题、摘要等信息。\n\n"
            "请基于**文件内容（标题、摘要、片段）**，为每一个聚类同时输出：\n"
            "  · name：清晰说明该组文件所属的**具体业务主题或核心领域**（例如'大模型对齐与评测论文'、'2024年度清华大学课程资料'，4-15个汉字），必须具有极强的辨识度和内容指向性，严禁泛泛而谈（不能只写'项目文件'或'参考资料'），不要书名号/引号/emoji，"
            "**绝对不能直接用某个具体文件的标题或文件名**，不同聚类必须彼此区分）；\n"
            "  · keywords：3-5个完整的核心内容词语（每个2-8个字符），"
            "**绝对不要出现无意义的单字母、一半的断词（如'a', 'Induction-'）或语言碎片，优先提取具有专业意义的业务名词，不要使用 v1/v2/final/PDF 之类的版本标识或扩展名**。\n"
            f"{intent_hint}\n"
            f"{chr(10).join(cluster_blocks)}\n\n"
            "请严格按以下 JSON 格式返回，clusters 数组长度必须等于聚类数量：\n"
            '{"clusters": [{"name": "主题名", "keywords": ["关键词1","关键词2","关键词3"]}, ...]}\n'
        )

        try:
            response = self.client.chat.completions.create(
                model=settings.CHAT_MODEL,
                messages=[
                    {"role": "system", "content": "你是中文文档主题命名专家，只返回严格的 JSON。"},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            data = json.loads(content)
            items = data.get("clusters") or data.get("names") or []
            if not isinstance(items, list):
                raise ValueError(f"clusters 字段不是列表: {items}")

            for i, c in enumerate(clusters):
                item = items[i] if i < len(items) else None
                if isinstance(item, dict):
                    name = (item.get("name") or "").strip()
                    keywords = item.get("keywords") or []
                    if isinstance(keywords, list):
                        keywords = [str(k).strip() for k in keywords if str(k).strip()][:5]
                    else:
                        keywords = []
                    c.name = name or self._fallback_cluster_name(c.files)
                    if keywords:
                        c.keywords = keywords
                elif isinstance(item, str) and item.strip():
                    # 兼容旧格式
                    c.name = item.strip()
                else:
                    c.name = self._fallback_cluster_name(c.files)
            logger.info(f"LLM 命名完成: {[(c.name, c.keywords) for c in clusters]}")
        except Exception as e:
            logger.warning(f"LLM 主题命名失败，退回启发式: {e}")
            for c in clusters:
                c.name = self._fallback_cluster_name(c.files)

    def _fallback_cluster_name(self, files: List[FileInfo]) -> str:
        """LLM 不可用时的关键词启发式命名 —— 不直接使用任何单个文件名。"""
        if not files:
            return "未命名聚类"

        # 中文停用词 + 常见无意义 token
        stop = {
            "的", "了", "和", "与", "及", "或", "在", "是", "对", "for", "the",
            "and", "of", "to", "a", "an", "doc", "docx", "pdf", "md", "txt",
            "v1", "v2", "final", "draft", "report", "新", "新的", "副本",
        }

        tokens: List[str] = []
        for f in files[:10]:
            base = re.sub(r"\.[a-zA-Z0-9]+$", "", f.name)
            parts = re.split(r"[\s_\-.，。、,]+", base)
            tokens.extend(parts)
            if f.title:
                tokens.extend(re.split(r"[\s_\-.，。、,]+", f.title))

        cleaned = [
            t for t in tokens
            if t and len(t) > 1 and t.lower() not in stop and not t.isdigit()
        ]
        if not cleaned:
            return f"{files[0].file_type.value} 集合"

        top = [w for w, _ in Counter(cleaned).most_common(3)]
        name = " · ".join(top)
        return name[:14] if len(name) > 14 else name

    def _adjust_by_intent(
        self,
        clusters: List[ClusterInfo],
        intents: List[str]
    ) -> List[ClusterInfo]:
        """根据用户意图调整聚类（多意图融合为单向量）"""
        try:
            # 为每个意图生成向量，然后取平均代表"用户综合意图"
            response = self.client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=intents
            )
            intent_vecs = np.array([d.embedding for d in response.data])
            intent_embedding = intent_vecs.mean(axis=0)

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
