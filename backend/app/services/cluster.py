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
        
        self.provider = settings.LLM_PROVIDER.lower()
        if self.provider == "gemini":
            self.client = OpenAI(
                api_key=settings.GEMINI_API_KEY,
                base_url=settings.GEMINI_BASE_URL
            )
            self.chat_model = settings.GEMINI_CHAT_MODEL
            self.embedding_model = settings.GEMINI_EMBEDDING_MODEL
            logger.info("Initialized ClusterService with Gemini Provider")
        else:
            # Default to Volcengine
            self.client = OpenAI(
                api_key=settings.ARK_API_KEY,
                base_url=settings.ARK_BASE_URL
            )
            self.chat_model = settings.ARK_CHAT_MODEL
            self.embedding_model = settings.ARK_EMBEDDING_MODEL
            logger.info("Initialized ClusterService with Volcengine Provider")

    def cluster_files(
        self,
        files: List[FileInfo],
        intents: Optional[List[str]] = None,
        num_clusters: Optional[int] = None,
        include_time: bool = True,
        include_projects: bool = True
    ) -> List[ClusterInfo]:
        """
        对文件进行聚类 (Intent-First Bucketing)
        """
        if not files:
            return []

        # 标准化 intents
        intents = [s.strip() for s in (intents or []) if s and s.strip()]

        # 1. 识别项目文件夹 (保持物理结构)
        if include_projects:
            project_groups = self._group_by_project(files)
        else:
            project_groups = {"other": files}

        all_clusters = []
        files_to_cluster_mathematically = []

        # 处理项目文件夹
        for project_name, project_files in project_groups.items():
            if project_name != "other" and include_projects:
                labels = np.zeros(len(project_files))
                clusters = self._create_clusters(project_files, labels, project_name)
                for c in clusters:
                    c.name = f"📁 项目：{project_name}"
                    c.keywords = ["项目源码", "工程目录"]
                all_clusters.extend(clusters)
            else:
                # 收集非项目文件进行语义聚类
                files_to_cluster_mathematically.extend(project_files)

        if not files_to_cluster_mathematically:
            return self._classify_usage_types(all_clusters)

        # 2. 意图先行 (Intent-First Bucketing)
        intent_clusters = []
        remaining_files = files_to_cluster_mathematically
        
        if intents:
            intent_clusters, remaining_files = self._cluster_by_intent(
                files_to_cluster_mathematically, 
                intents
            )
            all_clusters.extend(intent_clusters)

        # 3. 剩余文件进行数学聚类 (K-Means)
        if remaining_files:
            if len(remaining_files) < 2:
                all_clusters.append(self._create_single_file_cluster(remaining_files[0], "other"))
            else:
                # 计算相似度
                sim_matrix = self._compute_similarity_matrix(remaining_files, include_time)
                
                # 决定 K 值
                if num_clusters is not None:
                    k = min(num_clusters, len(remaining_files))
                else:
                    k = self._choose_k(sim_matrix, len(remaining_files))
                
                labels = self._perform_clustering(sim_matrix, n_clusters=k)
                math_clusters = self._create_clusters(remaining_files, labels, "math")
                
                # 4. 只对数学聚类进行 LLM 命名，并汇集调试日志
                self._name_clusters_with_llm(math_clusters, intents)
                
                for c in math_clusters:
                    # 汇集该聚类下所有文件的调试标记
                    rejection_logs = []
                    for f in c.files:
                        if f.description and "[DEBUG:" in f.description:
                            # 提取标记内容并存入聚类日志
                            start_idx = f.description.find("[DEBUG:")
                            end_idx = f.description.find("]", start_idx)
                            if start_idx != -1 and end_idx != -1:
                                log_msg = f.description[start_idx + 7 : end_idx].strip()
                                rejection_logs.append(f"File: {f.name} | {log_msg}")
                                # 清理文件摘要，避免泄露调试信息给前端主视图
                                f.description = f.description[:start_idx].strip()
                    
                    if rejection_logs:
                        c.debug_log = rejection_logs
                    elif intents:
                        c.debug_log = ["All files in this cluster were rejected from your intents due to insufficient similarity or margin."]
                    else:
                        c.debug_log = ["Files were automatically grouped based on semantic content (no intents provided)."]

                all_clusters.extend(math_clusters)

        # 5. 最后进行用途分类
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
        first_valid_dim = 2048
        for file in files:
            if file.embedding:
                embeddings.append(file.embedding)
                first_valid_dim = len(file.embedding)
            else:
                embeddings.append(None)

        # 用正确维度的零向量填充 None
        processed_embeddings = []
        for e in embeddings:
            if e is None:
                processed_embeddings.append([0.0] * first_valid_dim)
            else:
                processed_embeddings.append(e)

        embeddings_array = np.array(processed_embeddings)

        # 计算语义相似度（余弦相似度）
        semantic_sim = cosine_similarity(embeddings_array)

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
        Use LLM to generate descriptive names and keywords for each cluster in English.
        """
        if not clusters:
            return

        cluster_blocks = []
        for idx, c in enumerate(clusters):
            sample_files = c.files[:6]
            lines = []
            for f in sample_files:
                bits = []
                if f.title and f.title.strip() and f.title.strip() != f.name:
                    bits.append(f"Title: {f.title.strip()}")
                if f.description and f.description.strip():
                    desc = f.description.strip()[:80]
                    bits.append(f"Summary: {desc}")
                if f.content_preview and not bits:
                    preview = f.content_preview.strip()[:120]
                    if preview:
                        bits.append(f"Preview: {preview}")
                hint = "; ".join(bits) if bits else "(No preview available)"
                lines.append(f"  - File: {f.name} | {hint}")
            cluster_blocks.append(
                f"Cluster #{idx} ({c.file_count} files):\n" + "\n".join(lines)
            )

        intent_hint = ""
        if intents:
            intent_hint = (
                f"\nUser organization intents: {'; '.join(intents)}\n"
                "Please try to align the names with these intents if they match the content.\n"
            )

        prompt = (
            "You are a document organization assistant. Below are groups of documents identified by a clustering algorithm.\n\n"
            "Based on the provided titles, summaries, and previews, generate for each cluster:\n"
            "  · name: A clear, specific topic name (e.g., 'Vision Transformer Research', '2024 Financial Planning', 3-8 words). "
            "It must be highly descriptive and specific. Do not use generic names like 'Project Files' or 'Documents'. "
            "Do not use quotes, emojis, or specific file titles as the name.\n"
            "  · keywords: 3-5 core keywords (2-15 characters each). Use specific business or technical terms.\n"
            f"{intent_hint}\n"
            f"{chr(10).join(cluster_blocks)}\n\n"
            "Return the results strictly in this JSON format, matching the number of clusters:\n"
            '{"clusters": [{"name": "Topic Name", "keywords": ["kw1","kw2","kw3"]}, ...]}\n'
        )

        try:
            response = self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": "You are a document organization expert. Return ONLY JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            data = json.loads(content)
            items = data.get("clusters") or []
            
            for i, c in enumerate(clusters):
                item = items[i] if i < len(items) else None
                if isinstance(item, dict):
                    name = (item.get("name") or "").strip()
                    keywords = item.get("keywords") or []
                    
                    # Mathematical clusters get the (Automatic) suffix to distinguish them
                    final_name = name or self._fallback_cluster_name(c.files)
                    if c.id.startswith("math_") and intents:
                        c.name = f"⚙️ {final_name} (Automatic)"
                    else:
                        c.name = final_name
                    
                    if isinstance(keywords, list):
                        c.keywords = [str(k).strip() for k in keywords][:5]
                else:
                    c.name = self._fallback_cluster_name(c.files)
            
            logger.info(f"LLM Naming Complete: {[c.name for c in clusters]}")
        except Exception as e:
            logger.warning(f"LLM naming failed, falling back to heuristic: {e}")
            for c in clusters:
                c.name = self._fallback_cluster_name(c.files)

    def _fallback_cluster_name(self, files: List[FileInfo]) -> str:
        """Heuristic naming in English when LLM is unavailable."""
        if not files:
            return "Unnamed Cluster"

        # English stop words
        stop = {
            "the", "and", "a", "an", "of", "to", "for", "in", "is", "on", "at", 
            "by", "with", "from", "doc", "docx", "pdf", "md", "txt", "v1", "v2", 
            "final", "draft", "report", "new", "copy", "summary", "notes"
        }

        tokens: List[str] = []
        for f in files[:10]:
            # Remove extension
            base = re.sub(r"\.[a-zA-Z0-9]+$", "", f.name)
            # Split by common delimiters
            parts = re.split(r"[\s_\-. \/,]+", base)
            tokens.extend(parts)
            if f.title:
                tokens.extend(re.split(r"[\s_\-. \/,]+", f.title))

        cleaned = [
            t for t in tokens
            if t and len(t) > 1 and t.lower() not in stop and not t.isdigit()
        ]
        if not cleaned:
            return f"{files[0].file_type.value.capitalize()} Collection"

        top = [w.capitalize() for w, _ in Counter(cleaned).most_common(3)]
        name = " - ".join(top)
        return name[:25]

    def _cluster_by_intent(
        self,
        files: List[FileInfo],
        intents: List[str]
    ) -> Tuple[List[ClusterInfo], List[FileInfo]]:
        """
        根据用户意图进行初步分桶聚类

        Returns:
            (意图聚类列表, 未分配的文件列表)
        """
        if not files or not intents:
            return [], files

        try:
            # 1. 为每个意图生成向量
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=intents
            )
            intent_embeddings = [d.embedding for d in response.data]
            
            # 2. 准备文件向量
            file_embeddings = []
            valid_files = []
            for f in files:
                if f.embedding:
                    file_embeddings.append(f.embedding)
                    valid_files.append(f)
            
            if not valid_files:
                for f in files:
                    f.description = (f.description or "") + " [DEBUG: File has no embedding vectors (API may have failed during scan)]"
                return [], files

            # 3. 计算所有文件与所有意图的相似度矩阵
            sim_matrix = cosine_similarity(file_embeddings, intent_embeddings)
            
            # 4. 执行分配
            intent_buckets: Dict[int, List[FileInfo]] = {i: [] for i in range(len(intents))}
            intent_debug_logs: Dict[int, List[str]] = {i: [] for i in range(len(intents))}
            unassigned_files = []
            
            for i, file in enumerate(valid_files):
                sorted_indices = np.argsort(sim_matrix[i])[::-1]
                best_intent_idx = sorted_indices[0]
                best_score = sim_matrix[i][best_intent_idx]
                
                # Further lower threshold to 0.35 for better matching with vague intents
                absolute_threshold = 0.35 
                log_prefix = f"File: {file.name} | "

                if len(intents) == 1:
                    score_info = f"Score: {best_score:.4f}"
                    if best_score >= absolute_threshold:
                        intent_buckets[best_intent_idx].append(file)
                        intent_debug_logs[best_intent_idx].append(log_prefix + score_info + " [MATCH SUCCESS]")
                    else:
                        unassigned_files.append(file)
                        file.description = (file.description or "") + f" [DEBUG: Rejected from '{intents[best_intent_idx]}' score {best_score:.4f} < {absolute_threshold}]"
                else:
                    second_best_idx = sorted_indices[1]
                    second_best_score = sim_matrix[i][second_best_idx]
                    margin = best_score - second_best_score
                    
                    score_info = f"Best({intents[best_intent_idx]}): {best_score:.4f}, Runner-up: {second_best_score:.4f}, Margin: {margin:.4f}"
                    
                    # Be much more aggressive in assigning to intents. 
                    # If it's a decent match (>0.5) OR it passes threshold with even a tiny margin, accept it.
                    if best_score >= 0.50 or (best_score >= absolute_threshold and (margin >= 0.005 or best_score > 0.45)):
                        intent_buckets[best_intent_idx].append(file)
                        intent_debug_logs[best_intent_idx].append(log_prefix + score_info + " [MATCH SUCCESS]")
                    else:
                        unassigned_files.append(file)
                        reason = f"score {best_score:.4f} low" if best_score < absolute_threshold else f"margin {margin:.4f} low"
                        file.description = (file.description or "") + f" [DEBUG: Rejected from '{intents[best_intent_idx]}' {reason}]"
            
            # 5. 转换为 ClusterInfo 对象
            intent_clusters = []
            for idx, bucket_files in intent_buckets.items():
                if not bucket_files:
                    continue
                    
                intent_name = intents[idx]
                cluster = ClusterInfo(
                    id=f"intent_cluster_{idx}",
                    name=f"🎯 {intent_name}",
                    files=bucket_files,
                    file_count=len(bucket_files),
                    created_date=datetime.now(),
                    keywords=self._extract_keywords(bucket_files),
                    time_range=self._compute_time_range(bucket_files),
                    debug_log=intent_debug_logs[idx]
                )
                intent_clusters.append(cluster)
                
            return intent_clusters, unassigned_files

        except Exception as e:
            logger.error(f"意图分桶失败: {e}")
            for f in files:
                f.description = (f.description or "") + f" [DEBUG: Intent API Error: {str(e)}]"
            return [], files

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
