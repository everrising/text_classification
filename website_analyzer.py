import json
import re
from typing import Optional, List, Dict
from urllib.parse import urlparse

import requests

from config import get_model_config


WEBSITE_ANALYSIS_PROMPT = """你是一位专业的网站分析专家。请根据用户输入的网站名或描述，分析并确定用户想要访问的网站。

用户输入：{user_input}

请分析用户输入并提供以下信息：
1. 如果用户输入的是完整的URL，直接返回该URL
2. 如果用户输入的是网站名或描述，请分析并确定最可能的网站URL
3. 考虑网站的常见域名和官方网址

请严格按照以下JSON格式输出，不要添加任何其他内容：
{{
    "website_name": "网站名称",
    "url": "网站完整URL地址",
    "description": "网站简要描述",
    "confidence": 0.95,
    "reason": "分析理由"
}}

要求：
1. website_name：网站的正式名称
2. url：网站的完整URL地址，必须以http://或https://开头
3. description：网站的简要类型描述，如"新闻网站"、"科技资讯网站"等
4. confidence：0到1之间的浮点数，表示你对分析结果的确信程度
5. reason：用1-2句话简要说明分析理由
6. 输出必须是有效的JSON格式，不要包含markdown代码块标记

常见网站映射（供参考）：
- 新华网：https://www.xinhuanet.com
- 人民网：https://www.people.com.cn
- 央视网：https://www.cctv.com
- 新浪：https://www.sina.com.cn
- 网易：https://www.163.com
- 腾讯新闻：https://news.qq.com
- 搜狐：https://www.sohu.com
- 百度：https://www.baidu.com
- 谷歌：https://www.google.com
- 知乎：https://www.zhihu.com
- 微博：https://weibo.com
- 豆瓣：https://www.douban.com
- 今日头条：https://www.toutiao.com
- 澎湃新闻：https://www.thepaper.cn
- 界面新闻：https://www.jiemian.com
- 36氪：https://36kr.com
- 虎嗅网：https://www.huxiu.com
- 科技日报：http://www.techdaily.cn
- 中国日报：https://cn.chinadaily.com.cn
- 环球网：https://www.huanqiu.com
- 中新网：https://www.chinanews.com
"""


class WebsiteAnalyzer:
    """网站分析器类，使用大模型API解析用户输入的网站名"""

    def __init__(self):
        self.config = get_model_config()
        self.api_key = self.config.get("api_key", "")
        self.model_name = self.config.get("model_name", "")
        self.base_url = self.config.get("base_url", "")
        self.provider = self.config.get("provider", "deepseek")

        self.common_websites = {
            "新华网": "https://www.xinhuanet.com",
            "xinhua": "https://www.xinhuanet.com",
            "人民网": "https://www.people.com.cn",
            "people": "https://www.people.com.cn",
            "央视网": "https://www.cctv.com",
            "cctv": "https://www.cctv.com",
            "新浪": "https://www.sina.com.cn",
            "sina": "https://www.sina.com.cn",
            "网易": "https://www.163.com",
            "163": "https://www.163.com",
            "腾讯新闻": "https://news.qq.com",
            "腾讯": "https://news.qq.com",
            "qq新闻": "https://news.qq.com",
            "搜狐": "https://www.sohu.com",
            "sohu": "https://www.sohu.com",
            "百度": "https://www.baidu.com",
            "baidu": "https://www.baidu.com",
            "谷歌": "https://www.google.com",
            "google": "https://www.google.com",
            "知乎": "https://www.zhihu.com",
            "zhihu": "https://www.zhihu.com",
            "微博": "https://weibo.com",
            "weibo": "https://weibo.com",
            "豆瓣": "https://www.douban.com",
            "douban": "https://www.douban.com",
            "今日头条": "https://www.toutiao.com",
            "头条": "https://www.toutiao.com",
            "toutiao": "https://www.toutiao.com",
            "澎湃新闻": "https://www.thepaper.cn",
            "澎湃": "https://www.thepaper.cn",
            "界面新闻": "https://www.jiemian.com",
            "界面": "https://www.jiemian.com",
            "36氪": "https://36kr.com",
            "36kr": "https://36kr.com",
            "虎嗅网": "https://www.huxiu.com",
            "虎嗅": "https://www.huxiu.com",
            "huxiu": "https://www.huxiu.com",
            "科技日报": "http://www.techdaily.cn",
            "中国日报": "https://cn.chinadaily.com.cn",
            "环球网": "https://www.huanqiu.com",
            "中新网": "https://www.chinanews.com",
        }

    def analyze(self, user_input: str) -> Optional[Dict]:
        """
        分析用户输入的网站名或网址，返回网站信息

        Args:
            user_input: 用户输入的网站名或网址

        Returns:
            包含网站信息的字典，格式为：
            {
                "website_name": "网站名称",
                "url": "网站完整URL地址",
                "description": "网站简要描述",
                "confidence": 0.95,
                "reason": "分析理由"
            }
            如果分析失败返回None
        """
        if not user_input or not user_input.strip():
            return None

        user_input = user_input.strip()

        if self._is_valid_url(user_input):
            return self._analyze_url(user_input)

        common_result = self._check_common_websites(user_input)
        if common_result:
            return common_result

        if self.api_key:
            try:
                result = self._analyze_with_llm(user_input)
                if result:
                    return result
            except Exception as e:
                print(f"使用大模型分析失败: {e}")

        return self._default_analysis(user_input)

    def _is_valid_url(self, text: str) -> bool:
        """检查是否为有效的URL"""
        try:
            result = urlparse(text)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    def _analyze_url(self, url: str) -> Dict:
        """分析URL并返回网站信息"""
        parsed = urlparse(url)
        domain = parsed.netloc

        website_name = self._extract_website_name_from_domain(domain)

        return {
            "website_name": website_name,
            "url": url,
            "description": "用户指定的网站",
            "confidence": 1.0,
            "reason": f"用户直接提供了URL地址: {url}"
        }

    def _extract_website_name_from_domain(self, domain: str) -> str:
        """从域名中提取网站名称"""
        domain = domain.lower()

        domain_mappings = {
            "xinhuanet.com": "新华网",
            "news.cn": "新华网",
            "people.com.cn": "人民网",
            "cctv.com": "央视网",
            "sina.com.cn": "新浪",
            "163.com": "网易",
            "qq.com": "腾讯",
            "sohu.com": "搜狐",
            "baidu.com": "百度",
            "google.com": "谷歌",
            "zhihu.com": "知乎",
            "weibo.com": "微博",
            "douban.com": "豆瓣",
            "toutiao.com": "今日头条",
            "thepaper.cn": "澎湃新闻",
            "jiemian.com": "界面新闻",
            "36kr.com": "36氪",
            "huxiu.com": "虎嗅网",
            "techdaily.cn": "科技日报",
            "chinadaily.com.cn": "中国日报",
            "huanqiu.com": "环球网",
            "chinanews.com": "中新网",
        }

        for pattern, name in domain_mappings.items():
            if pattern in domain:
                return name

        parts = domain.split('.')
        if len(parts) >= 2:
            return parts[-2].capitalize()

        return "未知网站"

    def _check_common_websites(self, user_input: str) -> Optional[Dict]:
        """检查是否为常见网站"""
        user_input_lower = user_input.lower()

        for name, url in self.common_websites.items():
            if name.lower() == user_input_lower or user_input_lower in name.lower():
                return {
                    "website_name": name,
                    "url": url,
                    "description": self._get_website_description(name),
                    "confidence": 0.95,
                    "reason": f"匹配到常见网站: {name}"
                }

        return None

    def _get_website_description(self, name: str) -> str:
        """获取网站描述"""
        descriptions = {
            "新华网": "中国国家级重点新闻网站",
            "人民网": "中国共产党中央委员会机关报",
            "央视网": "中央电视台官方网站",
            "新浪": "综合门户网站",
            "网易": "综合门户网站",
            "腾讯新闻": "腾讯旗下新闻平台",
            "搜狐": "综合门户网站",
            "百度": "搜索引擎",
            "谷歌": "搜索引擎",
            "知乎": "问答社区",
            "微博": "社交媒体平台",
            "豆瓣": "兴趣社区",
            "今日头条": "个性化资讯平台",
            "澎湃新闻": "时政与思想新闻平台",
            "界面新闻": "商业新闻平台",
            "36氪": "科技创业媒体",
            "虎嗅网": "商业资讯平台",
            "科技日报": "科技类报纸",
            "中国日报": "英文日报",
            "环球网": "环球时报旗下网站",
            "中新网": "中国新闻社旗下网站",
        }
        return descriptions.get(name, "网站")

    def _analyze_with_llm(self, user_input: str) -> Optional[Dict]:
        """使用大模型API分析用户输入"""
        prompt = WEBSITE_ANALYSIS_PROMPT.format(user_input=user_input)

        try:
            response = self._call_api(prompt)
            if response:
                result = self._parse_response(response)
                if result:
                    return result
        except Exception as e:
            print(f"大模型API调用失败: {e}")

        return None

    def _call_api(self, prompt: str) -> Optional[str]:
        """调用大模型API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位专业的网站分析专家，擅长根据用户输入确定网站名称和URL。"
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

        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"API调用失败: {e}")
            return None

    def _parse_response(self, response_text: str) -> Optional[Dict]:
        """解析API响应"""
        try:
            response_data = json.loads(response_text)

            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]

                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)

                    url = result.get("url", "")
                    if url and self._is_valid_url(url):
                        return {
                            "website_name": result.get("website_name", "未知网站"),
                            "url": url,
                            "description": result.get("description", "网站"),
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

    def _default_analysis(self, user_input: str) -> Optional[Dict]:
        """默认分析策略，当所有方法都失败时使用"""
        if not user_input:
            return None

        if "." in user_input and " " not in user_input:
            url = f"https://{user_input}" if not user_input.startswith("http") else user_input
            return {
                "website_name": user_input.split(".")[0].capitalize() if "." in user_input else user_input,
                "url": url,
                "description": "用户输入的网站",
                "confidence": 0.5,
                "reason": f"假设输入为域名，自动添加协议前缀: {url}"
            }

        return {
            "website_name": user_input,
            "url": f"https://www.{user_input}.com",
            "description": "用户输入的网站",
            "confidence": 0.3,
            "reason": f"使用默认规则构造URL: https://www.{user_input}.com"
        }
