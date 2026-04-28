import json
import time
from typing import List, Optional

import requests

from config import get_model_config, DEFAULT_CATEGORIES


CLASSIFICATION_PROMPT = """你是一位专业的新闻内容分类专家。请根据以下文章内容，将其归类到最合适的一个分类中。

可选分类列表：
{categories}

文章内容：
{article_text}

请严格按照以下JSON格式输出，不要添加任何其他内容：
{{
    "category": "分类名称",
    "confidence": 0.95,
    "reason": "简要说明为什么选择这个分类"
}}

要求：
1. 必须从给定的分类列表中选择一个最合适的分类
2. confidence 是0到1之间的浮数字，表示你对这个分类的确信程度
3. reason 用1-2句话简要说明分类理由
4. 输出必须是有效的JSON格式，不要包含markdown代码块标记
"""

STRATEGIC_ANALYSIS_PROMPT = """你是一位资深的战略分析师，拥有20年以上的行业分析经验。你的任务不是简单地复述新闻，而是要深入分析这些新闻背后的意义、趋势和战略价值。

【当前时间】{current_time}

【分析对象】以下是从{website_name}抓取的{article_count}篇新闻文章：

{articles_content}

【用户关注领域】{interested_categories}

---

## 你的角色定位

你是用户的专属战略分析师。请发挥你作为大模型在数据处理和跨领域关联方面的独特优势：
1. 你可以同时分析多篇文章，发现人类难以察觉的关联
2. 你拥有更广阔的知识背景，可以提供相关领域的背景知识
3. 你可以进行多维度的分析，从宏观到微观

## 请按以下结构生成深度分析报告

### 一、执行摘要
用200字以内，给出最核心的洞察和结论。这应该是忙碌的决策者首先阅读的部分。

### 二、今日热点全景扫描
按重要性排序，概述今日的主要新闻主题。不仅仅是罗列，要说明：
- 哪些是真正的热点（多篇文章同时报道）
- 哪些可能产生长期影响
- 不同媒体对同一事件的报道角度有何差异

### 三、深度战略分析

【趋势洞察】
- 从这些新闻中，你观察到了哪些正在形成的趋势？
- 这些趋势与过去一周/一月的新闻相比有何变化？
- 哪些趋势正在加速，哪些正在放缓？

【关联分析】
- 这些看似独立的新闻之间有何内在联系？
- 某个领域的变化可能如何影响其他领域？
- 是否存在"蝴蝶效应"的可能性？

【风险与机会评估】
- 从这些新闻中，可以识别出哪些潜在的风险？
- 同时存在哪些被忽视的机会？
- 对于不同类型的受众（投资者、政策制定者、普通公众），各自应该关注什么？

### 四、数据驱动的洞察
- 统计分析：各领域文章数量分布说明了什么？
- 时间维度：今日新闻与近期趋势的对比
- 关键词分析：哪些词汇频繁出现，反映了什么社会情绪？

### 五、知识附注与背景解读
这是你区别于普通新闻摘要的关键！请为重要主题补充：
- 相关的历史背景
- 行业基础知识
- 类似事件的历史案例
- 关键数据指标
- 国际比较视角

### 六、行动建议与展望
基于以上分析，给出：
- 短期（1-7天）需要关注的信号
- 中期（1-3个月）可能的发展方向
- 长期（3-12个月）的战略意义

---

## 写作风格要求

1. **有人味，不机械**：使用自然、专业但友好的语言，就像一位经验丰富的分析师在与客户对话
2. **有态度，不中立**：作为战略分析师，你应该有自己的判断和观点，不要只是客观罗列
3. **有深度，不表面**：要问"为什么"和"意味着什么"，而不仅仅是"发生了什么"
4. **有数据，不空洞**：尽可能使用具体的数字、比例、时间框架
5. **有温度，不冰冷**：考虑这些新闻对普通人的影响

## 重要提醒

- 如果用户指定了感兴趣的领域，请对这些领域进行特别深入的分析
- 如果某些领域缺乏足够的信息，请诚实指出，并基于现有信息给出合理推测
- 对于不确定的信息，使用"可能"、"似乎"、"有待观察"等谨慎的措辞
- 不要编造信息，所有分析必须基于提供的新闻内容和你的常识知识

---

现在，请开始你的深度战略分析。记住：你不是在写新闻摘要，你是在为用户提供战略价值。你的目标是让用户读完后惊呼："原来如此！我之前没想到这一层！"
"""


class TextClassifier:
    """文本分类器类"""

    DEFAULT_MAX_RETRIES = 3
    DEFAULT_RETRY_DELAY = 2.0
    DEFAULT_TIMEOUT = 90

    def __init__(self, categories: List[str] = None, max_retries: int = None, retry_delay: float = None, timeout: int = None):
        """
        初始化文本分类器

        Args:
            categories: 分类列表
            max_retries: API调用最大重试次数
            retry_delay: 重试间隔时间（秒）
            timeout: API调用超时时间（秒）
        """
        self.config = get_model_config()
        self.categories = categories or DEFAULT_CATEGORIES
        self.api_key = self.config.get("api_key", "")
        self.model_name = self.config.get("model_name", "")
        self.base_url = self.config.get("base_url", "")
        self.provider = self.config.get("provider", "deepseek")

        self.max_retries = max_retries if max_retries is not None else self.DEFAULT_MAX_RETRIES
        self.retry_delay = retry_delay if retry_delay is not None else self.DEFAULT_RETRY_DELAY
        self.timeout = timeout if timeout is not None else self.DEFAULT_TIMEOUT

        if not self.api_key:
            raise ValueError("API Key 未配置，请在 .env 文件中设置 API_KEY")

    def classify(self, text: str) -> Optional[dict]:
        """对单篇文本进行分类"""
        if not text or len(text.strip()) < 10:
            return None

        prompt = self._build_prompt(text)

        try:
            response = self._call_api(prompt)
            if response:
                result = self._parse_response(response)
                if result:
                    return result
        except Exception as e:
            print(f"分类失败: {e}")

        return None

    def _build_prompt(self, text: str) -> str:
        """构建分类提示词"""
        categories_str = "\n".join([f"- {cat}" for cat in self.categories])
        return CLASSIFICATION_PROMPT.format(
            categories=categories_str,
            article_text=text
        )

    def _call_api(self, prompt: str) -> Optional[str]:
        """调用API，包含重试机制"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位专业的新闻分类专家，擅长根据文章内容进行准确分类。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,
            "max_tokens": 500,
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

    def _parse_response(self, response_text: str) -> Optional[dict]:
        """解析API响应"""
        try:
            response_data = json.loads(response_text)

            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]

                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)

                    category = result.get("category", "")
                    if category and category in self.categories:
                        return {
                            "category": category,
                            "confidence": result.get("confidence", 0.0),
                            "reason": result.get("reason", ""),
                        }
                    elif category:
                        for cat in self.categories:
                            if cat in category or category in cat:
                                return {
                                    "category": cat,
                                    "confidence": result.get("confidence", 0.0),
                                    "reason": result.get("reason", ""),
                                }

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

    def classify_batch(self, articles: List[dict], delay: float = 0.1) -> List[dict]:
        """批量分类文章 (优化版: 减少延迟)"""
        results = []
        total = len(articles)

        for i, article in enumerate(articles, 1):
            print(f"正在分类第 {i}/{total} 篇文章...")

            text = article.get("combined_text", "")
            classification = self.classify(text)

            if classification:
                article_with_category = article.copy()
                article_with_category.update({
                    "category": classification.get("category"),
                    "confidence": classification.get("confidence"),
                    "category_reason": classification.get("reason"),
                })
                results.append(article_with_category)
            else:
                article_with_category = article.copy()
                article_with_category.update({
                    "category": "未分类",
                    "confidence": 0.0,
                    "category_reason": "分类失败",
                })
                results.append(article_with_category)

            if i < total:
                time.sleep(delay)

        return results

    def summarize(
        self, 
        articles: List[dict], 
        interested_categories: List[str] = None,
        website_name: str = "未知网站",
        current_time: str = None
    ) -> Optional[str]:
        """
        Perform deep strategic analysis on multiple articles, generate professional analysis report

        Args:
            articles: List of articles
            interested_categories: List of user interested categories
            website_name: Source website name
            current_time: Current time string

        Returns:
            Strategic analysis report text, returns None if failed
        """
        from datetime import datetime
        
        if not articles:
            return None
        
        if interested_categories is None:
            interested_categories = []
        
        if current_time is None:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        articles_content = []
        for i, article in enumerate(articles, 1):
            title = article.get("title", "无标题")
            content = article.get("cleaned_content", article.get("content", ""))
            category = article.get("category", "未分类")
            publish_time = article.get("publish_time", "未知时间")
            articles_content.append(
                f"【文章 {i}】\n"
                f"分类: {category}\n"
                f"标题: {title}\n"
                f"发布时间: {publish_time}\n"
                f"内容摘要: {content[:600]}\n"
            )

        interested_str = "、".join(interested_categories) if interested_categories else "所有领域"

        prompt = STRATEGIC_ANALYSIS_PROMPT.format(
            current_time=current_time,
            website_name=website_name,
            article_count=len(articles),
            articles_content="\n".join(articles_content),
            interested_categories=interested_str
        )

        print(f"\n[生成战略分析报告] 来源网站: {website_name}")
        print(f"[生成战略分析报告] 文章数量: {len(articles)} 篇")
        if interested_categories:
            print(f"[生成战略分析报告] 关注领域: {interested_str}")
        print("[生成战略分析报告] 正在调用API生成深度分析...")

        try:
            response = self._call_api_for_strategic_analysis(prompt)
            if response:
                return response.strip()
        except Exception as e:
            print(f"生成战略分析报告失败: {e}")

        return None

    def _call_api_for_summary(self, prompt: str) -> Optional[str]:
        """调用API生成摘要"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位专业的新闻编辑，擅长将多篇新闻汇总成简洁的新闻简报。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 800,
        }

        url = f"{self.base_url.rstrip('/')}/chat/completions"

        last_exception = None
        for attempt in range(self.max_retries):
            try:
                print(f"  [API调用] 摘要生成 尝试 {attempt + 1}/{self.max_retries}...")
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

    def _call_api_for_strategic_analysis(self, prompt: str) -> Optional[str]:
        """调用API生成战略分析报告"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a senior strategic analyst with keen insights and rich industry knowledge. You excel at discovering trends, identifying connections from vast amounts of information, and providing deep strategic insights. Your analysis should be data-driven and human-centric."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 3000,
        }

        url = f"{self.base_url.rstrip('/')}/chat/completions"

        last_exception = None
        for attempt in range(self.max_retries):
            try:
                print(f"  [API调用] 战略分析 尝试 {attempt + 1}/{self.max_retries}...")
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
