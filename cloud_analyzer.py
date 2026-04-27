import json
import time
from typing import List, Dict, Optional
from dataclasses import dataclass

import requests

from config import get_model_config
from correlation_cloud import CorrelationCloudData, CloudNode, CloudEdge, CloudGroup


CLOUD_ANALYSIS_PROMPT = """你是一位专业的新闻内容分析师。请根据以下相关性云图数据，对文章之间的关联性进行深入分析，并生成一篇综合性的分析文章。

【云图数据概览】
- 总文章数: {total_nodes} 篇
- 关联边数: {total_edges} 条
- 领域组数: {total_groups} 个
- 生成时间: {generate_time}

【文章列表】
{articles_list}

【关联关系摘要】
{relationships_summary}

【领域分布】
{domain_distribution}

请基于以上信息，生成一篇深度分析文章，要求：

## 分析内容要求：

1. **整体概览**：
   - 概括所有文章的主要领域分布
   - 描述文章之间的关联紧密程度
   - 指出最核心的主题或领域

2. **领域关联分析**：
   - 分析各个领域之间的关联关系
   - 指出哪些领域联系最为紧密
   - 分析跨领域关联的文章特点

3. **关键文章识别**：
   - 识别出在云图中处于核心位置的文章
   - 分析这些文章为什么成为关键节点
   - 描述它们如何连接其他文章

4. **趋势洞察**：
   - 从文章关联中发现潜在的趋势
   - 分析哪些主题正在形成热点
   - 预测可能的发展方向

5. **综合思维总结**：
   - 将所有关联信息综合起来
   - 形成一个统一的分析视角
   - 给出有深度的见解

## 输出格式要求：
- 生成一篇流畅的分析文章，约800-1500字
- 使用清晰的段落和逻辑结构
- 语言专业但易懂
- 可以使用小标题来组织内容
- 直接输出文章内容，不需要JSON格式
"""


CLOUD_SUMMARY_PROMPT = """你是一位专业的新闻编辑。请根据以下相关性云图数据，生成一份简洁的云图分析摘要。

【云图数据】
- 文章数: {total_nodes} 篇
- 关联边: {total_edges} 条
- 领域数: {total_groups} 个

【主要领域】
{main_domains}

【关键关联】
{key_relationships}

请生成一份简洁的分析摘要，要求：
1. 概括云图展示的主要内容
2. 指出最核心的关联关系
3. 分析领域之间的关联性
4. 字数控制在300-500字

直接输出摘要内容，不需要JSON格式。
"""


@dataclass
class CloudAnalysisResult:
    """云图分析结果"""
    full_analysis: str
    summary: str
    key_insights: List[str]
    domain_analysis: Dict[str, str]
    generate_time: str


class CloudAnalyzer:
    """云图分析器 - 使用大模型分析相关性云图并生成分析文章"""
    
    DEFAULT_MAX_RETRIES = 3
    DEFAULT_RETRY_DELAY = 2.0
    DEFAULT_TIMEOUT = 120
    
    def __init__(self, max_retries: int = None, retry_delay: float = None, timeout: int = None):
        """
        初始化云图分析器
        
        Args:
            max_retries: API调用最大重试次数
            retry_delay: 重试间隔时间（秒）
            timeout: API调用超时时间（秒）
        """
        self.config = get_model_config()
        self.api_key = self.config.get("api_key", "")
        self.model_name = self.config.get("model_name", "")
        self.base_url = self.config.get("base_url", "")
        self.provider = self.config.get("provider", "deepseek")
        
        self.max_retries = max_retries if max_retries is not None else self.DEFAULT_MAX_RETRIES
        self.retry_delay = retry_delay if retry_delay is not None else self.DEFAULT_RETRY_DELAY
        self.timeout = timeout if timeout is not None else self.DEFAULT_TIMEOUT
        
        if not self.api_key:
            raise ValueError("API Key 未配置，请在 .env 文件中设置 API_KEY")
    
    def analyze_cloud(
        self,
        cloud_data: CorrelationCloudData
    ) -> Optional[CloudAnalysisResult]:
        """
        分析相关性云图并生成完整的分析结果
        
        Args:
            cloud_data: 相关性云图数据
        
        Returns:
            CloudAnalysisResult 对象，如果失败返回 None
        """
        print(f"\n{'='*60}")
        print(f"  开始分析相关性云图")
        print(f"{'='*60}")
        
        articles_list = self._format_articles_list(cloud_data.nodes)
        relationships_summary = self._format_relationships_summary(cloud_data.edges, cloud_data.nodes)
        domain_distribution = self._format_domain_distribution(cloud_data.groups, cloud_data.nodes)
        
        print(f"  准备分析数据...")
        print(f"  - 文章列表已生成: {len(cloud_data.nodes)} 篇")
        print(f"  - 关联关系已汇总: {len(cloud_data.edges)} 条")
        print(f"  - 领域分布已整理: {len(cloud_data.groups)} 个领域")
        
        full_prompt = CLOUD_ANALYSIS_PROMPT.format(
            total_nodes=len(cloud_data.nodes),
            total_edges=len(cloud_data.edges),
            total_groups=len(cloud_data.groups),
            generate_time=cloud_data.generate_time,
            articles_list=articles_list,
            relationships_summary=relationships_summary,
            domain_distribution=domain_distribution
        )
        
        print(f"\n  [步骤 1/2] 生成完整分析文章...")
        full_analysis = self._call_api_for_analysis(full_prompt, max_tokens=2000)
        
        if not full_analysis:
            print("  [警告] 完整分析生成失败")
            return None
        
        print("  [完成] 完整分析文章已生成")
        
        main_domains = self._format_main_domains(cloud_data.groups)
        key_relationships = self._format_key_relationships(cloud_data.edges, cloud_data.nodes)
        
        summary_prompt = CLOUD_SUMMARY_PROMPT.format(
            total_nodes=len(cloud_data.nodes),
            total_edges=len(cloud_data.edges),
            total_groups=len(cloud_data.groups),
            main_domains=main_domains,
            key_relationships=key_relationships
        )
        
        print(f"\n  [步骤 2/2] 生成摘要...")
        summary = self._call_api_for_analysis(summary_prompt, max_tokens=800)
        
        if not summary:
            print("  [警告] 摘要生成失败，使用默认摘要")
            summary = f"相关性云图包含 {len(cloud_data.nodes)} 篇文章，{len(cloud_data.edges)} 条关联关系。"
        
        print("  [完成] 摘要已生成")
        
        key_insights = self._extract_key_insights(full_analysis, cloud_data)
        domain_analysis = self._generate_domain_analysis(cloud_data)
        
        result = CloudAnalysisResult(
            full_analysis=full_analysis,
            summary=summary,
            key_insights=key_insights,
            domain_analysis=domain_analysis,
            generate_time=cloud_data.generate_time
        )
        
        print(f"\n{'='*60}")
        print(f"  云图分析完成")
        print(f"{'='*60}")
        print(f"  分析文章长度: {len(full_analysis)} 字")
        print(f"  摘要长度: {len(summary)} 字")
        print(f"  关键洞察数: {len(key_insights)} 个")
        print(f"{'='*60}\n")
        
        return result
    
    def _format_articles_list(self, nodes: List[CloudNode]) -> str:
        """格式化文章列表"""
        lines = []
        for i, node in enumerate(nodes, 1):
            is_main = node.metadata.get("is_main_article", True)
            main_mark = "★" if is_main else "○"
            lines.append(
                f"{i}. {main_mark} [{node.category}] {node.title}\n"
                f"   发布时间: {node.publish_time}\n"
                f"   内容预览: {node.content_preview[:100] if node.content_preview else '无'}..."
            )
        return "\n\n".join(lines)
    
    def _format_relationships_summary(
        self, 
        edges: List[CloudEdge], 
        nodes: List[CloudNode]
    ) -> str:
        """格式化关联关系摘要"""
        if not edges:
            return "无关联关系"
        
        node_map = {node.id: node for node in nodes}
        
        lines = []
        
        high_similarity = [e for e in edges if e.similarity >= 0.7]
        medium_similarity = [e for e in edges if 0.5 <= e.similarity < 0.7]
        low_similarity = [e for e in edges if e.similarity < 0.5]
        
        lines.append(f"关联关系统计:")
        lines.append(f"  - 高度相关 (≥70%): {len(high_similarity)} 条")
        lines.append(f"  - 中度相关 (50%-70%): {len(medium_similarity)} 条")
        lines.append(f"  - 低度相关 (<50%): {len(low_similarity)} 条")
        lines.append("")
        
        lines.append("关键关联关系示例:")
        
        sorted_edges = sorted(edges, key=lambda e: e.similarity, reverse=True)
        
        for i, edge in enumerate(sorted_edges[:10], 1):
            source_node = node_map.get(edge.source)
            target_node = node_map.get(edge.target)
            
            if source_node and target_node:
                lines.append(
                    f"{i}. [{source_node.category}] {source_node.title[:30]}...\n"
                    f"   ↔ [{target_node.category}] {target_node.title[:30]}...\n"
                    f"   相似度: {edge.similarity:.1%} | 关系类型: {edge.relationship_type}"
                )
                
                if edge.analysis_summary:
                    lines.append(f"   分析: {edge.analysis_summary[:100]}...")
                
                lines.append("")
        
        return "\n".join(lines)
    
    def _format_domain_distribution(
        self, 
        groups: List[CloudGroup], 
        nodes: List[CloudNode]
    ) -> str:
        """格式化领域分布"""
        if not groups:
            return "无领域分布信息"
        
        lines = []
        total_nodes = len(nodes)
        
        for i, group in enumerate(groups, 1):
            count = len(group.nodes)
            percentage = (count / total_nodes) * 100 if total_nodes > 0 else 0
            
            lines.append(
                f"{i}. {group.name}\n"
                f"   文章数: {count} 篇 ({percentage:.1f}%)\n"
                f"   组内平均相似度: {group.avg_similarity:.1%}"
            )
            
            if group.description:
                lines.append(f"   描述: {group.description}")
            
            lines.append("")
        
        return "\n".join(lines)
    
    def _format_main_domains(self, groups: List[CloudGroup]) -> str:
        """格式化主要领域"""
        if not groups:
            return "无领域信息"
        
        lines = []
        for group in groups[:5]:
            lines.append(f"- {group.name}: {len(group.nodes)} 篇文章")
        
        return "\n".join(lines)
    
    def _format_key_relationships(
        self, 
        edges: List[CloudEdge], 
        nodes: List[CloudNode]
    ) -> str:
        """格式化关键关联关系"""
        if not edges:
            return "无关联关系"
        
        node_map = {node.id: node for node in nodes}
        
        sorted_edges = sorted(edges, key=lambda e: e.similarity, reverse=True)
        
        lines = []
        for edge in sorted_edges[:5]:
            source_node = node_map.get(edge.source)
            target_node = node_map.get(edge.target)
            
            if source_node and target_node:
                lines.append(
                    f"- [{source_node.category}] {source_node.title[:20]}... ↔ "
                    f"[{target_node.category}] {target_node.title[:20]}... "
                    f"({edge.similarity:.0%}相似)"
                )
        
        return "\n".join(lines)
    
    def _extract_key_insights(
        self, 
        full_analysis: str, 
        cloud_data: CorrelationCloudData
    ) -> List[str]:
        """从分析中提取关键洞察"""
        insights = []
        
        if cloud_data.edges:
            avg_similarity = sum(e.similarity for e in cloud_data.edges) / len(cloud_data.edges)
            insights.append(f"文章间平均相似度为 {avg_similarity:.1%}，关联程度{'较高' if avg_similarity > 0.5 else '一般'}。")
        
        if cloud_data.groups:
            largest_group = max(cloud_data.groups, key=lambda g: len(g.nodes))
            insights.append(f"最大的领域是「{largest_group.name}」，包含 {len(largest_group.nodes)} 篇文章。")
        
        high_similarity_count = sum(1 for e in cloud_data.edges if e.similarity >= 0.7)
        if high_similarity_count > 0:
            insights.append(f"有 {high_similarity_count} 对文章高度相关（相似度≥70%），表明存在明显的主题集群。")
        
        main_articles = [n for n in cloud_data.nodes if n.metadata.get("is_main_article", True)]
        related_articles = [n for n in cloud_data.nodes if not n.metadata.get("is_main_article", True)]
        if related_articles:
            insights.append(f"深度探索发现 {len(related_articles)} 篇相关文章，扩展了主题的时间维度。")
        
        return insights
    
    def _generate_domain_analysis(self, cloud_data: CorrelationCloudData) -> Dict[str, str]:
        """生成各领域的分析"""
        domain_analysis = {}
        
        for group in cloud_data.groups:
            group_nodes = [n for n in cloud_data.nodes if n.id in group.nodes]
            
            if group_nodes:
                titles = [n.title for n in group_nodes]
                categories = set(n.category for n in group_nodes)
                
                analysis = f"该领域包含 {len(group_nodes)} 篇文章，"
                if len(categories) > 1:
                    analysis += f"涵盖 {len(categories)} 个子分类，"
                analysis += f"组内平均相似度为 {group.avg_similarity:.1%}。"
                
                if len(titles) >= 3:
                    analysis += f" 主要文章包括：{titles[0][:20]}...、{titles[1][:20]}... 等。"
                
                domain_analysis[group.name] = analysis
        
        return domain_analysis
    
    def _call_api_for_analysis(self, prompt: str, max_tokens: int = 1500) -> Optional[str]:
        """调用API进行分析"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        
        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位专业的新闻内容分析师，擅长从大量文章中发现关联关系、识别趋势，并生成有深度的分析文章。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": max_tokens,
        }
        
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        
        last_exception = None
        for attempt in range(self.max_retries):
            try:
                print(f"    [API调用] 尝试 {attempt + 1}/{self.max_retries}...")
                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                response_data = response.json()
                if "choices" in response_data and len(response_data["choices"]) > 0:
                    return response_data["choices"][0]["message"]["content"]
            except requests.exceptions.Timeout as e:
                last_exception = e
                print(f"    [API超时] 第 {attempt + 1} 次调用超时: {e}")
                if attempt < self.max_retries - 1:
                    print(f"    [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
            except requests.exceptions.RequestException as e:
                last_exception = e
                print(f"    [API失败] 第 {attempt + 1} 次调用失败: {e}")
                if hasattr(e, 'response') and e.response:
                    print(f"    [响应内容] {e.response.text[:500]}")
                if attempt < self.max_retries - 1:
                    print(f"    [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
        
        print(f"    [API最终失败] 所有 {self.max_retries} 次尝试均失败")
        print(f"    [错误信息] {last_exception}")
        return None
