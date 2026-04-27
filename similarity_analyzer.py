import json
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

import requests

from config import get_model_config


FAST_SIMILARITY_PROMPT = """快速分析两篇文章的相似度，只需输出JSON。

文章A: {title_a} ({category_a})
文章B: {title_b} ({category_b})

只需输出JSON，不要其他内容：
{{"similarity": 0.75, "same_domain": true}}

说明：
- similarity: 0-1之间的浮点数，表示整体相似度
- same_domain: 是否同领域（true/false）

快速判断规则：
1. 标题关键词重叠多 → 相似度高
2. 分类相同 → same_domain=true
3. 分类相关（如"科技"和"互联网"）→ same_domain=true
"""


SIMILARITY_PROMPT = """分析以下两篇文章的相似度，快速输出JSON。

【文章A】
标题：{title_a}
分类：{category_a}
内容摘要：{content_a}

【文章B】
标题：{title_b}
分类：{category_b}
内容摘要：{content_b}

输出JSON格式（只输出JSON，不要其他内容）：
{{
    "overall_similarity": 0.85,
    "domain_similarity": 0.90,
    "theme_similarity": 0.80,
    "event_similarity": 0.75,
    "keyword_overlap": 0.85,
    "context_consistency": 0.80,
    "analysis_summary": "简要说明相似性评估的理由",
    "shared_domains": ["领域1"],
    "related_keywords": ["关键词1"]
}}

要求：
- 所有相似度分数均为0到1之间的浮点数
- overall_similarity 是综合评估的总相似度
- 只输出有效的JSON，不要markdown标记
"""


DOMAIN_SIMILARITY_PROMPT = """快速分析两篇文章的领域相似度，只需输出JSON。

文章A: {title_a} ({category_a})
文章B: {title_b} ({category_b})

输出JSON：
{{
    "same_domain": true,
    "domain_similarity_score": 0.95,
    "primary_domain": "主要领域",
    "secondary_domains": [],
    "analysis": "简要说明判断依据"
}}

只输出JSON，不要其他内容。"""


@dataclass
class SimilarityResult:
    """相似度分析结果"""
    article_a_id: str
    article_b_id: str
    overall_similarity: float
    domain_similarity: float
    theme_similarity: float
    event_similarity: float
    keyword_overlap: float
    context_consistency: float
    analysis_summary: str
    shared_domains: List[str]
    related_keywords: List[str]
    
    def meets_threshold(self, threshold: float = 0.6) -> bool:
        """检查总相似度是否达到阈值"""
        return self.overall_similarity >= threshold
    
    def meets_domain_threshold(self, threshold: float = 0.7) -> bool:
        """检查领域相似度是否达到阈值"""
        return self.domain_similarity >= threshold


class SimilarityAnalyzer:
    """文章相似度分析器 - 使用大模型API进行综合思维评估"""
    
    DEFAULT_MAX_RETRIES = 3
    DEFAULT_RETRY_DELAY = 2.0
    DEFAULT_TIMEOUT = 90
    DEFAULT_SIMILARITY_THRESHOLD = 0.6
    DEFAULT_DOMAIN_THRESHOLD = 0.7
    
    def __init__(self, max_retries: int = None, retry_delay: float = None, timeout: int = None):
        """
        初始化相似度分析器
        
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
    
    def analyze_pair(
        self,
        article_a: Dict,
        article_b: Dict,
        use_fast_mode: bool = True,
        use_domain_focus: bool = False
    ) -> Optional[SimilarityResult]:
        """
        分析两篇文章的相似度
        
        Args:
            article_a: 第一篇文章字典，需包含 title, category, cleaned_content 或 content
            article_b: 第二篇文章字典
            use_fast_mode: 是否使用快速模式（默认True，速度更快但结果较粗糙）
            use_domain_focus: 是否使用领域聚焦模式（只评估领域相似度）
        
        Returns:
            SimilarityResult 对象，如果失败返回 None
        """
        title_a = article_a.get("title", "无标题")
        title_b = article_b.get("title", "无标题")
        category_a = article_a.get("category", "未分类")
        category_b = article_b.get("category", "未分类")
        
        content_a = article_a.get("cleaned_content", article_a.get("content", ""))
        content_b = article_b.get("cleaned_content", article_b.get("content", ""))
        
        content_a_preview = content_a[:200] if content_a else ""
        content_b_preview = content_b[:200] if content_b else ""
        
        if len(content_a_preview) < len(content_a) if content_a else 0:
            content_a_preview += "..."
        if len(content_b_preview) < len(content_b) if content_b else 0:
            content_b_preview += "..."
        
        article_a_id = article_a.get("url", title_a)
        article_b_id = article_b.get("url", title_b)
        
        if use_fast_mode:
            return self._analyze_fast_pair(
                article_a_id, article_b_id,
                title_a, title_b,
                category_a, category_b
            )
        elif use_domain_focus:
            return self._analyze_domain_pair(
                article_a_id, article_b_id,
                title_a, title_b,
                category_a, category_b,
                content_a_preview, content_b_preview
            )
        else:
            return self._analyze_full_pair(
                article_a_id, article_b_id,
                title_a, title_b,
                category_a, category_b,
                content_a_preview, content_b_preview
            )
    
    def _analyze_fast_pair(
        self,
        article_a_id: str,
        article_b_id: str,
        title_a: str,
        title_b: str,
        category_a: str,
        category_b: str
    ) -> Optional[SimilarityResult]:
        """执行快速相似度分析（最快，结果较粗糙）"""
        prompt = FAST_SIMILARITY_PROMPT.format(
            title_a=title_a,
            title_b=title_b,
            category_a=category_a,
            category_b=category_b
        )
        
        print(f"\n[快速相似度分析] 正在分析:")
        print(f"  文章A: {title_a[:40]}...")
        print(f"  文章B: {title_b[:40]}...")
        
        try:
            response = self._call_api(prompt, max_tokens=100, is_fast_mode=True)
            if response:
                result = self._parse_fast_response(response)
                if result:
                    similarity = result.get("similarity", 0.0)
                    same_domain = result.get("same_domain", False)
                    
                    domain_sim = similarity if same_domain else similarity * 0.5
                    
                    return SimilarityResult(
                        article_a_id=article_a_id,
                        article_b_id=article_b_id,
                        overall_similarity=similarity,
                        domain_similarity=domain_sim,
                        theme_similarity=similarity * 0.9,
                        event_similarity=similarity * 0.7,
                        keyword_overlap=similarity * 0.8,
                        context_consistency=similarity * 0.85,
                        analysis_summary=f"快速分析：领域{'相同' if same_domain else '不同'}，整体相似度 {similarity:.1%}",
                        shared_domains=[category_a] if same_domain else [],
                        related_keywords=[]
                    )
        except Exception as e:
            print(f"  [快速相似度分析失败] {e}")
        
        return None
    
    def _analyze_full_pair(
        self,
        article_a_id: str,
        article_b_id: str,
        title_a: str,
        title_b: str,
        category_a: str,
        category_b: str,
        content_a: str,
        content_b: str
    ) -> Optional[SimilarityResult]:
        """执行完整的相似度分析"""
        prompt = SIMILARITY_PROMPT.format(
            title_a=title_a,
            title_b=title_b,
            category_a=category_a,
            category_b=category_b,
            content_a=content_a,
            content_b=content_b
        )
        
        print(f"\n[相似度分析] 正在分析:")
        print(f"  文章A: {title_a[:40]}...")
        print(f"  文章B: {title_b[:40]}...")
        
        try:
            response = self._call_api(prompt)
            if response:
                result = self._parse_similarity_response(response)
                if result:
                    return SimilarityResult(
                        article_a_id=article_a_id,
                        article_b_id=article_b_id,
                        overall_similarity=result.get("overall_similarity", 0.0),
                        domain_similarity=result.get("domain_similarity", 0.0),
                        theme_similarity=result.get("theme_similarity", 0.0),
                        event_similarity=result.get("event_similarity", 0.0),
                        keyword_overlap=result.get("keyword_overlap", 0.0),
                        context_consistency=result.get("context_consistency", 0.0),
                        analysis_summary=result.get("analysis_summary", ""),
                        shared_domains=result.get("shared_domains", []),
                        related_keywords=result.get("related_keywords", [])
                    )
        except Exception as e:
            print(f"  [相似度分析失败] {e}")
        
        return None
    
    def _analyze_domain_pair(
        self,
        article_a_id: str,
        article_b_id: str,
        title_a: str,
        title_b: str,
        category_a: str,
        category_b: str,
        content_a: str,
        content_b: str
    ) -> Optional[SimilarityResult]:
        """执行领域聚焦的相似度分析"""
        prompt = DOMAIN_SIMILARITY_PROMPT.format(
            title_a=title_a,
            title_b=title_b,
            category_a=category_a,
            category_b=category_b,
            content_a=content_a,
            content_b=content_b
        )
        
        print(f"\n[领域相似度分析] 正在分析:")
        print(f"  文章A: {title_a[:40]}...")
        print(f"  文章B: {title_b[:40]}...")
        
        try:
            response = self._call_api(prompt)
            if response:
                result = self._parse_domain_response(response)
                if result:
                    domain_sim = result.get("domain_similarity_score", 0.0)
                    return SimilarityResult(
                        article_a_id=article_a_id,
                        article_b_id=article_b_id,
                        overall_similarity=domain_sim,
                        domain_similarity=domain_sim,
                        theme_similarity=domain_sim * 0.8,
                        event_similarity=domain_sim * 0.6,
                        keyword_overlap=domain_sim * 0.7,
                        context_consistency=domain_sim * 0.75,
                        analysis_summary=result.get("analysis", ""),
                        shared_domains=result.get("secondary_domains", []) + [result.get("primary_domain", "")],
                        related_keywords=[]
                    )
        except Exception as e:
            print(f"  [领域相似度分析失败] {e}")
        
        return None
    
    def analyze_batch(
        self,
        articles: List[Dict],
        similarity_threshold: float = None,
        domain_threshold: float = None,
        use_fast_mode: bool = True,
        use_domain_focus: bool = False,
        delay: float = 0.5
    ) -> Tuple[List[SimilarityResult], List[Tuple[int, int]]]:
        """
        批量分析文章之间的相似度
        
        Args:
            articles: 文章列表
            similarity_threshold: 总相似度阈值，超过此值认为文章相关
            domain_threshold: 领域相似度阈值，超过此值认为领域相关
            use_fast_mode: 是否使用快速模式（默认True，速度更快）
            use_domain_focus: 是否使用领域聚焦模式
            delay: API调用间隔时间（默认0.5秒，更快）
        
        Returns:
            (similarity_results, related_pairs) - 相似度结果列表和相关文章对索引
        """
        if similarity_threshold is None:
            similarity_threshold = self.DEFAULT_SIMILARITY_THRESHOLD
        if domain_threshold is None:
            domain_threshold = self.DEFAULT_DOMAIN_THRESHOLD
        
        n = len(articles)
        if n < 2:
            return [], []
        
        similarity_results = []
        related_pairs = []
        
        total_pairs = (n * (n - 1)) // 2
        print(f"\n{'='*60}")
        print(f"  批量相似度分析开始")
        print(f"{'='*60}")
        print(f"  文章数量: {n} 篇")
        print(f"  需分析的文章对: {total_pairs} 对")
        print(f"  相似度阈值: {similarity_threshold:.0%}")
        print(f"  领域相似度阈值: {domain_threshold:.0%}")
        
        if use_fast_mode:
            mode_text = "快速模式（最快）"
        elif use_domain_focus:
            mode_text = "领域聚焦模式"
        else:
            mode_text = "完整分析模式（最慢）"
        print(f"  分析模式: {mode_text}")
        print(f"{'='*60}\n")
        
        processed = 0
        for i in range(n):
            for j in range(i + 1, n):
                processed += 1
                print(f"[进度 {processed}/{total_pairs}] 分析第 {i+1} 篇与第 {j+1} 篇...")
                
                result = self.analyze_pair(
                    articles[i], 
                    articles[j], 
                    use_fast_mode=use_fast_mode,
                    use_domain_focus=use_domain_focus
                )
                
                if result:
                    similarity_results.append(result)
                    
                    if result.meets_threshold(similarity_threshold):
                        related_pairs.append((i, j))
                        print(f"  [相关] 总相似度: {result.overall_similarity:.1%}, 领域相似度: {result.domain_similarity:.1%}")
                    elif result.meets_domain_threshold(domain_threshold):
                        print(f"  [领域相关] 领域相似度: {result.domain_similarity:.1%}")
                    else:
                        print(f"  [不相关] 总相似度: {result.overall_similarity:.1%}")
                
                if processed < total_pairs:
                    time.sleep(delay)
        
        print(f"\n{'='*60}")
        print(f"  批量相似度分析完成")
        print(f"{'='*60}")
        print(f"  成功分析: {len(similarity_results)} 对")
        print(f"  相关文章对: {len(related_pairs)} 对")
        print(f"{'='*60}\n")
        
        return similarity_results, related_pairs
    
    def find_related_articles(
        self,
        target_article: Dict,
        articles: List[Dict],
        similarity_threshold: float = None,
        domain_threshold: float = None,
        max_results: int = 10,
        use_fast_mode: bool = True,
        use_domain_focus: bool = False,
        delay: float = 0.5
    ) -> List[Tuple[Dict, SimilarityResult]]:
        """
        找出与目标文章相关的其他文章
        
        Args:
            target_article: 目标文章
            articles: 待比较的文章列表
            similarity_threshold: 相似度阈值
            domain_threshold: 领域相似度阈值
            max_results: 最大返回结果数
            use_fast_mode: 是否使用快速模式（默认True）
            use_domain_focus: 是否使用领域聚焦模式
            delay: API调用间隔时间（默认0.5秒）
        
        Returns:
            列表，每个元素为 (相关文章, 相似度结果) 元组，按相似度降序排列
        """
        if similarity_threshold is None:
            similarity_threshold = self.DEFAULT_SIMILARITY_THRESHOLD
        if domain_threshold is None:
            domain_threshold = self.DEFAULT_DOMAIN_THRESHOLD
        
        results = []
        
        print(f"\n{'='*60}")
        print(f"  查找相关文章")
        print(f"{'='*60}")
        print(f"  目标文章: {target_article.get('title', '未知')[:50]}...")
        print(f"  待比较文章数: {len(articles)} 篇")
        
        if use_fast_mode:
            mode_text = "快速模式（最快）"
        elif use_domain_focus:
            mode_text = "领域聚焦模式"
        else:
            mode_text = "完整分析模式（最慢）"
        print(f"  分析模式: {mode_text}")
        print(f"{'='*60}\n")
        
        for i, article in enumerate(articles):
            print(f"[比较 {i+1}/{len(articles)}] {article.get('title', '未知')[:40]}...")
            
            result = self.analyze_pair(
                target_article,
                article,
                use_fast_mode=use_fast_mode,
                use_domain_focus=use_domain_focus
            )
            
            if result:
                if result.meets_threshold(similarity_threshold) or result.meets_domain_threshold(domain_threshold):
                    results.append((article, result))
                    print(f"  [相关] 总相似度: {result.overall_similarity:.1%}")
            
            if i < len(articles) - 1:
                time.sleep(delay)
        
        results.sort(key=lambda x: x[1].overall_similarity, reverse=True)
        
        print(f"\n[完成] 找到 {len(results)} 篇相关文章")
        if results:
            print(f"  最高相似度: {results[0][1].overall_similarity:.1%}")
        
        return results[:max_results]
    
    def _call_api(self, prompt: str, max_tokens: int = 300, is_fast_mode: bool = False) -> Optional[str]:
        """调用API
        
        Args:
            prompt: 提示词
            max_tokens: 最大token数，快速模式使用较小值
            is_fast_mode: 是否为快速模式（影响system提示词）
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        
        if is_fast_mode:
            system_content = "你是一个快速的JSON分析器，只输出JSON，不要其他内容。"
        else:
            system_content = "你是一位新闻内容分析专家，擅长分析文章相似度。只输出JSON，不要其他内容。"
        
        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": system_content
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.05,
            "max_tokens": max_tokens,
        }
        
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        
        last_exception = None
        for attempt in range(self.max_retries):
            try:
                print(f"  [API调用] 尝试 {attempt + 1}/{self.max_retries}...")
                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.text
            except requests.exceptions.Timeout as e:
                last_exception = e
                print(f"  [API超时] 第 {attempt + 1} 次调用超时: {e}")
                if attempt < self.max_retries - 1:
                    print(f"  [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
            except requests.exceptions.RequestException as e:
                last_exception = e
                print(f"  [API失败] 第 {attempt + 1} 次调用失败: {e}")
                if hasattr(e, 'response') and e.response:
                    print(f"  [响应内容] {e.response.text[:500]}")
                if attempt < self.max_retries - 1:
                    print(f"  [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
        
        print(f"  [API最终失败] 所有 {self.max_retries} 次尝试均失败")
        print(f"  [错误信息] {last_exception}")
        return None
    
    def _parse_similarity_response(self, response_text: str) -> Optional[Dict]:
        """解析相似度分析响应"""
        try:
            response_data = json.loads(response_text)
            
            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]
                
                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)
                    
                    required_fields = ["overall_similarity", "domain_similarity"]
                    if all(field in result for field in required_fields):
                        return result
                    
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
        except Exception as e:
            print(f"响应解析失败: {e}")
        
        return None
    
    def _parse_domain_response(self, response_text: str) -> Optional[Dict]:
        """解析领域相似度响应"""
        try:
            response_data = json.loads(response_text)
            
            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]
                
                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)
                    
                    required_fields = ["same_domain", "domain_similarity_score"]
                    if all(field in result for field in required_fields):
                        return result
                    
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
        except Exception as e:
            print(f"响应解析失败: {e}")
        
        return None
    
    def _parse_fast_response(self, response_text: str) -> Optional[Dict]:
        """解析快速模式响应（最简单的JSON）"""
        try:
            response_data = json.loads(response_text)
            
            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]
                
                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)
                    
                    if "similarity" in result:
                        return result
                    
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
        except Exception as e:
            print(f"响应解析失败: {e}")
        
        return None
    
    def _extract_json(self, text: str) -> Optional[str]:
        """从文本中提取JSON字符串"""
        text = text.strip()
        
        json_start = text.find('{')
        json_end = text.rfind('}')
        
        if json_start != -1 and json_end != -1 and json_end > json_start:
            json_str = text[json_start:json_end + 1]
            return json_str
        
        return None
