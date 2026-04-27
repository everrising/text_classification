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

SUMMARY_PROMPT = """你是一位专业的新闻编辑。请根据以下多篇新闻文章的内容，生成一份简洁的新闻简报。

新闻文章列表：
{articles_content}

请生成一份新闻简报，要求：
1. 汇总所有文章的主要内容，提炼关键信息
2. 按重要性或主题进行组织
3. 语言简洁明了，适合快速阅读
4. 字数控制在300-500字左右
5. 不要重复相同的信息

请直接输出新闻简报内容，不需要JSON格式。
"""

SUMMARY_PROMPT_WITH_INTERESTED_CATEGORIES = """你是一位专业的新闻编辑。请根据以下多篇新闻文章的内容，生成一份新闻简报。

【重要说明】
用户特别感兴趣的领域：{interested_categories}
请对**这些领域**的内容进行**详细总结**，其他领域的内容**简略介绍**即可。

新闻文章列表：
{articles_content}

请生成一份新闻简报，要求：
1. 对用户感兴趣的每一个领域（{interested_categories}）分别进行详细总结，包括：
   - **每个领域**的主要事件和趋势
   - **每个领域**的关键数据和重要信息
   - **每个领域**相关文章的完整内容概要
2. 对其他领域进行简要概述，仅保留最核心的信息
3. 按领域进行组织，所有感兴趣的领域都要放在前面并详细展开
4. 感兴趣领域的内容应占简报的60%以上篇幅
5. 确保**每一个**感兴趣的领域都有对应的总结内容，不要遗漏任何一个
6. 语言简洁明了，适合快速阅读
7. 不要重复相同的信息

请直接输出新闻简报内容，不需要JSON格式。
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

    def classify_batch(self, articles: List[dict], delay: float = 1.0) -> List[dict]:
        """批量分类文章"""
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

    def summarize(self, articles: List[dict], interested_categories: List[str] = None) -> Optional[str]:
        """
        对多篇文章进行摘要，生成新闻简报

        Args:
            articles: 文章列表
            interested_categories: 用户感兴趣的领域列表，如果提供则对这些领域详细总结

        Returns:
            新闻简报文本，如果失败返回None
        """
        if not articles:
            return None
        
        if interested_categories is None:
            interested_categories = []

        articles_content = []
        for i, article in enumerate(articles, 1):
            title = article.get("title", "无标题")
            content = article.get("cleaned_content", article.get("content", ""))
            category = article.get("category", "未分类")
            articles_content.append(f"【第{i}篇 - {category}】\n标题: {title}\n内容: {content[:500]}\n")

        if interested_categories:
            interested_str = "、".join(interested_categories)
            prompt = SUMMARY_PROMPT_WITH_INTERESTED_CATEGORIES.format(
                interested_categories=interested_str,
                articles_content="\n".join(articles_content)
            )
            print(f"\n[生成新闻简报] 用户感兴趣的领域: {interested_str}")
            print("[生成新闻简报] 将对这些领域进行详细总结...")
        else:
            prompt = SUMMARY_PROMPT.format(articles_content="\n".join(articles_content))
            print("\n[生成新闻简报] 未选择感兴趣领域，将生成均衡的新闻简报...")

        try:
            print("\n[生成新闻简报] 正在调用API...")
            response = self._call_api_for_summary(prompt)
            if response:
                return response.strip()
        except Exception as e:
            print(f"生成摘要失败: {e}")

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
