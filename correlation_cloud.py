import json
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass, asdict
from datetime import datetime

from similarity_analyzer import SimilarityAnalyzer, SimilarityResult


@dataclass
class CloudNode:
    """云图节点 - 代表一篇文章"""
    id: str
    title: str
    url: str
    category: str
    publish_time: str
    content_preview: str
    size: float = 1.0
    group: str = ""
    x: float = 0.0
    y: float = 0.0
    metadata: Dict = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if not self.group:
            self.group = self.category
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "url": self.url,
            "category": self.category,
            "publish_time": self.publish_time,
            "content_preview": self.content_preview,
            "size": self.size,
            "group": self.group,
            "x": self.x,
            "y": self.y,
            "metadata": self.metadata
        }


@dataclass
class CloudEdge:
    """云图边 - 代表两篇文章之间的关联"""
    source: str
    target: str
    weight: float
    similarity: float
    domain_similarity: float
    theme_similarity: float
    relationship_type: str
    shared_domains: List[str]
    related_keywords: List[str]
    analysis_summary: str
    
    def to_dict(self) -> Dict:
        return {
            "source": self.source,
            "target": self.target,
            "weight": self.weight,
            "similarity": self.similarity,
            "domain_similarity": self.domain_similarity,
            "theme_similarity": self.theme_similarity,
            "relationship_type": self.relationship_type,
            "shared_domains": self.shared_domains,
            "related_keywords": self.related_keywords,
            "analysis_summary": self.analysis_summary
        }


@dataclass
class CloudGroup:
    """云图节点组 - 代表一个领域或主题集群"""
    name: str
    nodes: List[str]
    central_node: str = ""
    avg_similarity: float = 0.0
    description: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "nodes": self.nodes,
            "central_node": self.central_node,
            "avg_similarity": self.avg_similarity,
            "description": self.description
        }


@dataclass
class CorrelationCloudData:
    """相关性云图完整数据"""
    nodes: List[CloudNode]
    edges: List[CloudEdge]
    groups: List[CloudGroup]
    metadata: Dict
    generate_time: str
    
    def to_dict(self) -> Dict:
        return {
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges],
            "groups": [group.to_dict() for group in self.groups],
            "metadata": self.metadata,
            "generate_time": self.generate_time
        }
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


class CorrelationCloudGenerator:
    """相关性云图生成器"""
    
    DEFAULT_SIMILARITY_THRESHOLD = 0.55
    DEFAULT_DOMAIN_THRESHOLD = 0.65
    DEFAULT_MIN_EDGE_WEIGHT = 0.3
    DEFAULT_MAX_NODES = 50
    
    CATEGORY_COLORS = {
        "政治": "#e74c3c",
        "经济": "#3498db",
        "科技": "#2ecc71",
        "文化": "#9b59b6",
        "教育": "#f39c12",
        "体育": "#1abc9c",
        "娱乐": "#e91e63",
        "社会": "#34495e",
        "国际": "#00bcd4",
        "军事": "#795548",
        "未分类": "#95a5a6"
    }
    
    def __init__(
        self,
        similarity_threshold: float = None,
        domain_threshold: float = None,
        use_domain_focus: bool = False
    ):
        """
        初始化相关性云图生成器
        
        Args:
            similarity_threshold: 总相似度阈值，超过此值创建边
            domain_threshold: 领域相似度阈值
            use_domain_focus: 是否使用领域聚焦模式
        """
        self.similarity_threshold = similarity_threshold if similarity_threshold is not None else self.DEFAULT_SIMILARITY_THRESHOLD
        self.domain_threshold = domain_threshold if domain_threshold is not None else self.DEFAULT_DOMAIN_THRESHOLD
        self.use_domain_focus = use_domain_focus
        
        try:
            self.analyzer = SimilarityAnalyzer()
        except ValueError as e:
            raise ValueError(f"相似度分析器初始化失败: {e}")
    
    def generate_cloud(
        self,
        articles: List[Dict],
        related_articles: List[Dict] = None,
        similarity_threshold: float = None,
        domain_threshold: float = None
    ) -> Optional[CorrelationCloudData]:
        """
        生成相关性云图
        
        Args:
            articles: 主要文章列表（推荐的文章）
            related_articles: 深度探索获取的相关文章（近期文章）
            similarity_threshold: 相似度阈值
            domain_threshold: 领域相似度阈值
        
        Returns:
            CorrelationCloudData 对象，如果失败返回 None
        """
        if similarity_threshold is None:
            similarity_threshold = self.similarity_threshold
        if domain_threshold is None:
            domain_threshold = self.domain_threshold
        
        all_articles = self._merge_articles(articles, related_articles)
        
        if len(all_articles) < 2:
            print("[警告] 文章数量不足，无法生成相关性云图（至少需要2篇文章）")
            return None
        
        if len(all_articles) > self.DEFAULT_MAX_NODES:
            print(f"[提示] 文章数量超过 {self.DEFAULT_MAX_NODES}，将只使用前 {self.DEFAULT_MAX_NODES} 篇")
            all_articles = all_articles[:self.DEFAULT_MAX_NODES]
        
        print(f"\n{'='*60}")
        print(f"  开始生成相关性云图")
        print(f"{'='*60}")
        print(f"  主要文章数: {len(articles)} 篇")
        print(f"  相关文章数: {len(related_articles) if related_articles else 0} 篇")
        print(f"  总文章数: {len(all_articles)} 篇")
        print(f"  相似度阈值: {similarity_threshold:.0%}")
        print(f"  领域相似度阈值: {domain_threshold:.0%}")
        print(f"{'='*60}\n")
        
        nodes = self._create_nodes(all_articles)
        
        similarity_results, related_indices = self.analyzer.analyze_batch(
            all_articles,
            similarity_threshold=similarity_threshold,
            domain_threshold=domain_threshold,
            use_domain_focus=self.use_domain_focus,
            delay=0.8
        )
        
        edges = self._create_edges(nodes, similarity_results, all_articles)
        
        groups = self._create_groups(nodes, edges, similarity_results)
        
        cloud_data = CorrelationCloudData(
            nodes=nodes,
            edges=edges,
            groups=groups,
            metadata={
                "total_articles": len(all_articles),
                "main_articles_count": len(articles),
                "related_articles_count": len(related_articles) if related_articles else 0,
                "similarity_threshold": similarity_threshold,
                "domain_threshold": domain_threshold,
                "use_domain_focus": self.use_domain_focus
            },
            generate_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        
        self._calculate_layout(cloud_data)
        
        print(f"\n{'='*60}")
        print(f"  相关性云图生成完成")
        print(f"{'='*60}")
        print(f"  节点数: {len(cloud_data.nodes)}")
        print(f"  边数: {len(cloud_data.edges)}")
        print(f"  领域组数: {len(cloud_data.groups)}")
        print(f"{'='*60}\n")
        
        return cloud_data
    
    def _merge_articles(
        self,
        main_articles: List[Dict],
        related_articles: List[Dict] = None
    ) -> List[Dict]:
        """合并主要文章和相关文章，去重"""
        if related_articles is None:
            related_articles = []
        
        seen_urls = set()
        merged = []
        
        for article in main_articles:
            url = article.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                article_copy = article.copy()
                article_copy["_is_main_article"] = True
                merged.append(article_copy)
        
        for article in related_articles:
            url = article.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                article_copy = article.copy()
                article_copy["_is_main_article"] = False
                merged.append(article_copy)
        
        return merged
    
    def _create_nodes(self, articles: List[Dict]) -> List[CloudNode]:
        """从文章列表创建云图节点"""
        nodes = []
        
        categories = {}
        for article in articles:
            category = article.get("category", "未分类")
            categories[category] = categories.get(category, 0) + 1
        
        max_count = max(categories.values()) if categories else 1
        
        for i, article in enumerate(articles):
            article_id = article.get("url", f"article_{i}")
            if not article_id:
                article_id = f"article_{i}"
            
            title = article.get("title", "无标题")
            url = article.get("url", "#")
            category = article.get("category", "未分类")
            publish_time = article.get("publish_time", "未知")
            
            content = article.get("cleaned_content", article.get("content", ""))
            content_preview = content[:200] if content else ""
            if len(content_preview) < len(content) if content else 0:
                content_preview += "..."
            
            category_count = categories.get(category, 1)
            size = 0.8 + (category_count / max_count) * 1.2
            
            is_main = article.get("_is_main_article", True)
            if is_main:
                size *= 1.3
            
            nodes.append(CloudNode(
                id=article_id,
                title=title,
                url=url,
                category=category,
                publish_time=publish_time,
                content_preview=content_preview,
                size=size,
                group=category,
                metadata={
                    "index": i,
                    "is_main_article": is_main,
                    "category_count": category_count
                }
            ))
        
        return nodes
    
    def _create_edges(
        self,
        nodes: List[CloudNode],
        similarity_results: List[SimilarityResult],
        articles: List[Dict]
    ) -> List[CloudEdge]:
        """从相似度结果创建云图边"""
        edges = []
        
        node_id_map = {node.id: node for node in nodes}
        node_index_map = {node.id: i for i, node in enumerate(nodes)}
        
        articles_by_url = {article.get("url", ""): article for article in articles}
        
        for result in similarity_results:
            source_id = result.article_a_id
            target_id = result.article_b_id
            
            if source_id not in node_id_map or target_id not in node_id_map:
                continue
            
            if result.overall_similarity < self.DEFAULT_MIN_EDGE_WEIGHT:
                continue
            
            weight = result.overall_similarity
            
            if result.overall_similarity >= self.similarity_threshold:
                relationship_type = "高度相关"
            elif result.domain_similarity >= self.domain_threshold:
                relationship_type = "领域相关"
            else:
                relationship_type = "弱相关"
            
            edge = CloudEdge(
                source=source_id,
                target=target_id,
                weight=weight,
                similarity=result.overall_similarity,
                domain_similarity=result.domain_similarity,
                theme_similarity=result.theme_similarity,
                relationship_type=relationship_type,
                shared_domains=result.shared_domains,
                related_keywords=result.related_keywords,
                analysis_summary=result.analysis_summary
            )
            edges.append(edge)
        
        return edges
    
    def _create_groups(
        self,
        nodes: List[CloudNode],
        edges: List[CloudEdge],
        similarity_results: List[SimilarityResult]
    ) -> List[CloudGroup]:
        """创建领域/主题群组"""
        groups = []
        
        category_map = {}
        for node in nodes:
            category = node.category
            if category not in category_map:
                category_map[category] = []
            category_map[category].append(node.id)
        
        edge_map = {}
        for edge in edges:
            key = tuple(sorted([edge.source, edge.target]))
            edge_map[key] = edge
        
        for category, node_ids in category_map.items():
            if len(node_ids) < 1:
                continue
            
            total_similarity = 0.0
            count = 0
            for i in range(len(node_ids)):
                for j in range(i + 1, len(node_ids)):
                    key = tuple(sorted([node_ids[i], node_ids[j]]))
                    if key in edge_map:
                        total_similarity += edge_map[key].similarity
                        count += 1
            
            avg_similarity = total_similarity / count if count > 0 else 0.0
            
            central_node = node_ids[0] if node_ids else ""
            
            group = CloudGroup(
                name=category,
                nodes=node_ids,
                central_node=central_node,
                avg_similarity=avg_similarity,
                description=f"{category}领域，包含 {len(node_ids)} 篇文章"
            )
            groups.append(group)
        
        groups.sort(key=lambda g: len(g.nodes), reverse=True)
        
        return groups
    
    def _calculate_layout(self, cloud_data: CorrelationCloudData):
        """计算节点的布局位置（简单的力导向布局简化版）"""
        import math
        import random
        
        nodes = cloud_data.nodes
        edges = cloud_data.edges
        
        if not nodes:
            return
        
        groups = cloud_data.groups
        group_centers = {}
        group_count = len(groups)
        
        for i, group in enumerate(groups):
            angle = (2 * math.pi * i) / group_count if group_count > 0 else 0
            radius = 150 + (i % 2) * 50
            group_centers[group.name] = {
                "x": 300 + radius * math.cos(angle),
                "y": 300 + radius * math.sin(angle)
            }
        
        node_positions = {}
        for node in nodes:
            group_center = group_centers.get(node.group, {"x": 300, "y": 300})
            offset_x = random.uniform(-80, 80)
            offset_y = random.uniform(-80, 80)
            node_positions[node.id] = {
                "x": group_center["x"] + offset_x,
                "y": group_center["y"] + offset_y
            }
        
        for iteration in range(10):
            for edge in edges:
                source_id = edge.source
                target_id = edge.target
                
                if source_id not in node_positions or target_id not in node_positions:
                    continue
                
                dx = node_positions[target_id]["x"] - node_positions[source_id]["x"]
                dy = node_positions[target_id]["y"] - node_positions[source_id]["y"]
                distance = math.sqrt(dx * dx + dy * dy) if dx * dx + dy * dy > 0 else 1
                
                optimal_distance = 100 - edge.weight * 50
                force = (distance - optimal_distance) * 0.05
                
                if distance > 0:
                    fx = (dx / distance) * force
                    fy = (dy / distance) * force
                    
                    node_positions[source_id]["x"] += fx
                    node_positions[source_id]["y"] += fy
                    node_positions[target_id]["x"] -= fx
                    node_positions[target_id]["y"] -= fy
            
            for i, node1 in enumerate(nodes):
                for j, node2 in enumerate(nodes):
                    if i >= j:
                        continue
                    
                    dx = node_positions[node2.id]["x"] - node_positions[node1.id]["x"]
                    dy = node_positions[node2.id]["y"] - node_positions[node1.id]["y"]
                    distance = math.sqrt(dx * dx + dy * dy) if dx * dx + dy * dy > 0 else 1
                    
                    if distance < 100:
                        repulsion = (100 - distance) * 0.1
                        fx = (dx / distance) * repulsion
                        fy = (dy / distance) * repulsion
                        
                        node_positions[node1.id]["x"] -= fx
                        node_positions[node1.id]["y"] -= fy
                        node_positions[node2.id]["x"] += fx
                        node_positions[node2.id]["y"] += fy
        
        for node in nodes:
            if node.id in node_positions:
                node.x = node_positions[node.id]["x"]
                node.y = node_positions[node.id]["y"]
    
    def get_category_colors(self) -> Dict[str, str]:
        """获取分类颜色映射"""
        return self.CATEGORY_COLORS.copy()
    
    def get_color_for_category(self, category: str) -> str:
        """获取指定分类的颜色"""
        return self.CATEGORY_COLORS.get(category, self.CATEGORY_COLORS["未分类"])
