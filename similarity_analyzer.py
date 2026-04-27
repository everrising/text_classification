import json
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

import requests

from config import get_model_config


SIMILARITY_PROMPT = """你是一位专业的新闻内容分析专家。请分析以下两篇文章的内容，从多个维度评估它们的相似度。

【文章A】
标题：{title_a}
分类：{category_a}
内容摘要：{content_a}

【文章B】
标题：{title_b}
分类：{category_b}
内容摘要：{content_b}

请从以下几个维度进行综合评估：

1. **领域相似度**：两篇文章是否属于同一或相近的领域（如政治、经济、科技、文化等）
2. **主题相关性**：两篇文章讨论的主题是否相关
3. **事件关联性**：两篇文章是否描述同一事件或相关事件
4. **关键词重叠**：两篇文章的关键词是否有明显重叠
5. **时间/背景一致性**：两篇文章的时间背景或语境是否一致

请严格按照以下JSON格式输出，不要添加任何其他内容：
{{
    "overall_similarity": 0.85,
    "domain_similarity": 0.90,
    "theme_similarity": 0.80,
    "event_similarity": 0.75,
    "keyword_overlap": 0.85,
    "context_consistency": 0.80,
    "analysis_summary": "简要说明两篇文章的相似点和差异点",
    "shared_domains": ["领域1", "领域2"],
    "related_keywords": ["关键词1", "关键词2"]
}}

要求：
1. 所有相似度分数均为0到1之间的浮点数
2. overall_similarity 是综合评估的总相似度
3. analysis_summary 用1-2句话简要说明相似性评估的理由
4. shared_domains 列出两篇文章共同涉及的领域
5. related_keywords 列出两篇文章共同或相关的关键词
6. 输出必须是有效的JSON格式，不要包含markdown代码块标记
"""


DOMAIN_SIMILARITY_PROMPT = """你是一位专业的新闻领域分类专家。请分析以下两篇文章的领域分类，判断它们的领域相似度。

【文章A】
标题：{title_a}
分类：{category_a}
内容摘要：{content_a}

【文章B】
标题：{title_b}
分类：{category_b}
内容摘要：{content_b}

请判断两篇文章是否属于同一或高度相关的领域。领域包括但不限于：政治、经济、科技、文化、教育、体育、娱乐、社会、国际、军事、环保、健康、法律等。

请严格按照以下JSON格式输出：
{{
    "same_domain": true,
    "domain_similarity_score": 0.95,
    "primary_domain": "主要领域",
    "secondary_domains": ["次要领域1", "次要领域2"],
    "analysis": "简要说明领域相似性的判断依据"
}}

要求：
1. same_domain: 如果两篇文章属于同一或高度相关领域则为true，否则为false
2. domain_similarity_score: 0到1之间的浮数字，表示领域相似程度
3. primary_domain: 两篇文章最主要的共同领域（如果有的话）
4. secondary_domains: 相关的次要领域列表
5. analysis: 1-2句话说明判断依据
"""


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
        use_domain_focus: bool = False
    ) -> Optional[SimilarityResult]:
        """
        分析两篇文章的相似度
        
        Args:
            article_a: 第一篇文章字典，需包含 title, category, cleaned_content 或 content
            article_b: 第二篇文章字典
            use_domain_focus: 是否使用领域聚焦模式（更快，只评估领域相似度）
        
        Returns:
            SimilarityResult 对象，如果失败返回 None
        """
        title_a = article_a.get("title", "无标题")
        title_b = article_b.get("title", "无标题")
        category_a = article_a.get("category", "未分类")
        category_b = article_b.get("category", "未分类")
        
        content_a = article_a.get("cleaned_content", article_a.get("content", ""))
        content_b = article_b.get("cleaned_content", article_b.get("content", ""))
        
        content_a_preview = content_a[:500] if content_a else ""
        content_b_preview = content_b[:500] if content_b else ""
        
        if len(content_a_preview) < len(content_a) if content_a else 0:
            content_a_preview += "..."
        if len(content_b_preview) < len(content_b) if content_b else 0:
            content_b_preview += "..."
        
        article_a_id = article_a.get("url", title_a)
        article_b_id = article_b.get("url", title_b)
        
        if use_domain_focus:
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
        use_domain_focus: bool = False,
        delay: float = 1.0
    ) -> Tuple[List[SimilarityResult], List[Tuple[int, int]]]:
        """
        批量分析文章之间的相似度
        
        Args:
            articles: 文章列表
            similarity_threshold: 总相似度阈值，超过此值认为文章相关
            domain_threshold: 领域相似度阈值，超过此值认为领域相关
            use_domain_focus: 是否使用领域聚焦模式
            delay: API调用间隔时间
        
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
        print(f"  分析模式: {'领域聚焦' if use_domain_focus else '完整分析'}")
        print(f"{'='*60}\n")
        
        processed = 0
        for i in range(n):
            for j in range(i + 1, n):
                processed += 1
                print(f"[进度 {processed}/{total_pairs}] 分析第 {i+1} 篇与第 {j+1} 篇...")
                
                result = self.analyze_pair(
                    articles[i], 
                    articles[j], 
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
        use_domain_focus: bool = False,
        delay: float = 1.0
    ) -> List[Tuple[Dict, SimilarityResult]]:
        """
        找出与目标文章相关的其他文章
        
        Args:
            target_article: 目标文章
            articles: 待比较的文章列表
            similarity_threshold: 相似度阈值
            domain_threshold: 领域相似度阈值
            max_results: 最大返回结果数
            use_domain_focus: 是否使用领域聚焦模式
            delay: API调用间隔时间
        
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
        print(f"{'='*60}\n")
        
        for i, article in enumerate(articles):
            print(f"[比较 {i+1}/{len(articles)}] {article.get('title', '未知')[:40]}...")
            
            result = self.analyze_pair(
                target_article,
                article,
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
    
    def _call_api(self, prompt: str) -> Optional[str]:
        """调用API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        
        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位专业的新闻内容分析专家，擅长从多个维度分析文章的相似度和关联性。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,
            "max_tokens": 1000,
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
    
    def _extract_json(self, text: str) -> Optional[str]:
        """从文本中提取JSON字符串"""
        text = text.strip()
        
        json_start = text.find('{')
        json_end = text.rfind('}')
        
        if json_start != -1 and json_end != -1 and json_end > json_start:
            json_str = text[json_start:json_end + 1]
            return json_str
        
        return None
