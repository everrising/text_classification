import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from config import get_model_config


DEEP_EXPLORE_PROMPT = """你是一位专业的新闻分析师。请根据以下多篇相关新闻文章，分析这个事件的发展脉络，并生成一份发展脉络介绍表。

相关新闻文章列表（按时间排序）：
{articles_content}

请分析这些新闻，从以下几个方面进行总结：

1. 事件发展时间线（按时间顺序梳理关键节点）
2. 事件背景与起因
3. 主要参与方及其立场
4. 事件的发展趋势与影响
5. 相关各方的反应与评论

请用清晰、有条理的方式呈现分析结果，语言简洁明了。直接输出分析内容，不需要JSON格式。

注意：
- 按时间顺序组织信息
- 突出关键事件和转折点
- 分析事件的深层影响和意义
- 字数控制在400-800字左右
"""


class DeepExplorer:
    """深度探索器 - 用于搜索相关新闻并生成发展脉络分析"""

    DEFAULT_MAX_RELATED_ARTICLES = 5
    DEFAULT_DAYS_BACK = 5

    def __init__(self, max_retries: int = 3, retry_delay: float = 2.0, timeout: int = 90):
        """
        初始化深度探索器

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

        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })

    def extract_keywords(self, title: str, content: str = "") -> List[str]:
        """
        从文章标题和内容中提取关键词

        Args:
            title: 文章标题
            content: 文章内容

        Returns:
            关键词列表
        """
        keywords = []

        stop_words = {
            "的", "了", "是", "在", "有", "和", "与", "或", "中", "上", "下", "这", "那",
            "将", "已", "被", "把", "让", "给", "到", "从", "向", "对", "为", "以",
            "及", "等", "也", "都", "就", "才", "又", "还", "更", "很", "太", "最",
            "一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "第",
            "个", "份", "篇", "条", "项", "名", "位", "次", "度", "分", "时",
            "年", "月", "日", "今", "明", "昨", "前", "后", "新", "旧", "大", "小",
            "多", "少", "高", "低", "长", "短", "快", "慢", "早", "晚", "好", "坏",
            "能", "会", "要", "想", "可", "应", "该", "须", "必", "需",
            "表示", "指出", "认为", "说明", "强调", "提到", "说道", "表示",
            "我们", "他们", "它们", "它", "我", "你", "他", "她",
            "什么", "怎么", "为什么", "哪", "谁", "多少", "几",
            "进行", "开展", "举行", "举办", "召开", "发布", "发表", "宣布",
            "可以", "可能", "能够", "需要", "要求", "希望", "愿意", "想要",
            "开始", "结束", "继续", "停止", "进行中", "正在", "已经", "正在进行",
            "关于", "对于", "由于", "因为", "所以", "因此", "但是", "然而",
            "如果", "假如", "即使", "虽然", "尽管", "不仅", "而且",
            "或者", "以及", "等等", "例如", "比如", "包括", "包含",
            "以来", "以来的", "以来的", "之间", "之中", "之内", "之外",
            "自己", "本身", "自身", "这样", "那样", "这些", "那些",
            "每个", "所有", "全部", "部分", "一些", "许多", "很多",
            "不同", "相同", "类似", "主要", "重要", "关键", "核心",
            "方面", "领域", "行业", "产业", "市场", "企业", "公司",
            "国家", "政府", "部门", "机构", "组织", "单位", "地方",
            "全国", "全省", "全市", "全县", "全区", "全市", "全省",
            "中国", "美国", "日本", "韩国", "英国", "法国", "德国",
            "北京", "上海", "广州", "深圳", "杭州", "南京", "武汉",
            "记者", "编辑", "编辑", "通讯员", "实习生", "本报", "本刊",
            "本报讯", "本报讯", "消息", "报道", "新闻", "快讯",
            "今天", "昨天", "明天", "日前", "近日", "近期", "最近",
            "上午", "下午", "晚上", "凌晨", "早晨", "傍晚", "深夜",
        }

        print(f"\n[关键词提取] 原始标题: {title}")

        combined_text = f"{title} {title} {title} {content[:800] if content else ''}"

        words = re.findall(r'[\u4e00-\u9fa5]{2,}|[A-Za-z]+', combined_text)

        word_freq = {}
        for word in words:
            if word not in stop_words and len(word) >= 2:
                word_freq[word] = word_freq.get(word, 0) + 1

        title_words = re.findall(r'[\u4e00-\u9fa5]{2,}|[A-Za-z]+', title)
        for word in title_words:
            if word not in stop_words and len(word) >= 2:
                word_freq[word] = word_freq.get(word, 0) + 5

        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)

        keywords = [word for word, freq in sorted_words[:15]]

        title_important = self._extract_title_entities(title)
        for entity in title_important:
            if entity not in keywords:
                keywords.insert(0, entity)

        single_words = re.findall(r'[\u4e00-\u9fa5]', title)
        for char in single_words:
            if char not in stop_words and len(char) == 1:
                if char not in keywords:
                    keywords.append(char)

        final_keywords = keywords[:12]
        print(f"[关键词提取] 提取的关键词: {', '.join(final_keywords)}")

        return final_keywords

    def _extract_title_entities(self, title: str) -> List[str]:
        """
        从标题中提取重要实体

        Args:
            title: 标题

        Returns:
            实体列表
        """
        entities = []

        patterns = [
            r'《([^》]+)》',
            r'"([^"]+)"',
            r"'([^']+)'",
            r'【([^】]+)】',
            r'「([^」]+)」',
            r'『([^』]+)』',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, title)
            entities.extend(matches)

        org_patterns = [
            r'([\u4e00-\u9fa5]{2,}(?:公司|集团|企业|机构|组织|协会|学会|联盟|中心|研究院|研究所|大学|学院|银行|证券|保险|基金|医院|学校))',
            r'([\u4e00-\u9fa5]{2,}(?:部|委|办|局|厅|署|会|院|府|社|台|报|网))',
            r'([\u4e00-\u9fa5]{2,}(?:省|市|县|区|镇|乡|村|街道))',
            r'([\u4e00-\u9fa5]{2,}(?:科技|技术|工程|项目|产品|服务|系统))',
        ]

        for pattern in org_patterns:
            matches = re.findall(pattern, title)
            entities.extend(matches)

        all_title_words = re.findall(r'[\u4e00-\u9fa5]{2,}|[A-Za-z]+', title)
        for word in all_title_words:
            if len(word) >= 2:
                entities.append(word)

        return list(set(entities))

    NEWS_WEBSITES = [
        {"name": "新华网", "url": "https://www.xinhuanet.com", "domain": "xinhuanet.com"},
        {"name": "人民网", "url": "https://www.people.com.cn", "domain": "people.com.cn"},
        {"name": "央视网", "url": "https://www.cctv.com", "domain": "cctv.com"},
        {"name": "腾讯新闻", "url": "https://news.qq.com", "domain": "qq.com"},
        {"name": "新浪新闻", "url": "https://news.sina.com.cn", "domain": "sina.com.cn"},
        {"name": "网易新闻", "url": "https://news.163.com", "domain": "163.com"},
        {"name": "搜狐新闻", "url": "https://news.sohu.com", "domain": "sohu.com"},
        {"name": "凤凰网", "url": "https://www.ifeng.com", "domain": "ifeng.com"},
    ]

    def search_related_articles(
        self,
        article_url: str,
        article_title: str,
        article_content: str = "",
        max_articles: int = DEFAULT_MAX_RELATED_ARTICLES,
        days_back: int = DEFAULT_DAYS_BACK
    ) -> List[Dict]:
        """
        搜索相关的新闻文章 - 从多个外部网站搜索

        Args:
            article_url: 原始文章URL
            article_title: 原始文章标题
            article_content: 原始文章内容
            max_articles: 最大返回文章数
            days_back: 回溯天数

        Returns:
            相关文章列表
        """
        print(f"\n[深度探索] 正在搜索相关新闻...")
        print(f"  原始文章: {article_title}")
        print(f"  回溯天数: {days_back} 天")

        keywords = self.extract_keywords(article_title, article_content)
        print(f"  提取关键词: {', '.join(keywords[:5])}")

        base_domain = self._extract_base_domain(article_url)
        print(f"  来源域名: {base_domain}")

        all_related_articles = []

        print(f"\n[多源搜索] 开始从多个新闻网站搜索相关文章...")
        
        original_domain_articles = []
        try:
            original_domain_articles = self._search_from_same_domain(
                base_domain,
                article_url,
                keywords,
                max_articles // 2,
                days_back
            )
            print(f"  [原始域名] 找到 {len(original_domain_articles)} 篇相关文章")
            all_related_articles.extend(original_domain_articles)
        except Exception as e:
            print(f"  [警告] 从原始域名搜索失败: {e}")

        if len(all_related_articles) < max_articles:
            try:
                external_articles = self._search_from_external_websites(
                    keywords,
                    max_articles - len(all_related_articles),
                    days_back,
                    exclude_domain=base_domain
                )
                print(f"  [外部网站] 找到 {len(external_articles)} 篇相关文章")
                all_related_articles.extend(external_articles)
            except Exception as e:
                print(f"  [警告] 从外部网站搜索失败: {e}")

        if not all_related_articles:
            print("  [提示] 未找到相关文章，将使用AI进行虚拟分析...")

        all_related_articles = self._filter_by_relevance(all_related_articles, keywords, max_articles)

        all_related_articles = self._deduplicate_articles(all_related_articles)

        print(f"\n[搜索完成] 总共找到 {len(all_related_articles)} 篇相关文章")

        return all_related_articles

    def _search_from_external_websites(
        self,
        keywords: List[str],
        max_articles: int,
        days_back: int,
        exclude_domain: str = ""
    ) -> List[Dict]:
        """
        从多个外部新闻网站搜索相关文章（优化版：并发搜索）

        Args:
            keywords: 关键词列表
            max_articles: 最大文章数
            days_back: 回溯天数
            exclude_domain: 要排除的域名

        Returns:
            相关文章列表
        """
        articles = []
        search_query = " ".join(keywords[:3]) if keywords else "新闻"
        
        print(f"\n[外部搜索] 搜索关键词: {search_query}")
        print(f"  将从以下网站并发搜索: {', '.join([w['name'] for w in self.NEWS_WEBSITES])}")

        websites_to_search = [
            w for w in self.NEWS_WEBSITES 
            if not (exclude_domain and exclude_domain in w["domain"])
        ]

        def search_website(website):
            try:
                print(f"  正在搜索 {website['name']} ({website['url']})...")
                site_articles = self._search_from_single_website(
                    website,
                    keywords,
                    max_articles,
                    days_back
                )
                print(f"    从 {website['name']} 找到 {len(site_articles)} 篇文章")
                return site_articles
            except Exception as e:
                print(f"    [警告] 搜索 {website['name']} 失败: {e}")
                return []

        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_website = {
                executor.submit(search_website, website): website 
                for website in websites_to_search
            }
            
            for future in as_completed(future_to_website):
                site_articles = future.result()
                articles.extend(site_articles)
                if len(articles) >= max_articles:
                    break

        return articles

    def _search_from_single_website(
        self,
        website: Dict,
        keywords: List[str],
        max_articles: int,
        days_back: int
    ) -> List[Dict]:
        """
        从单个新闻网站搜索相关文章

        Args:
            website: 网站信息字典（包含name, url, domain）
            keywords: 关键词列表
            max_articles: 最大文章数
            days_back: 回溯天数

        Returns:
            相关文章列表
        """
        articles = []
        
        common_news_paths = [
            "",
            "/politics", "/politics/", 
            "/world", "/world/",
            "/tech", "/tech/",
            "/finance", "/finance/",
            "/sports", "/sports/",
            "/entertainment", "/entertainment/",
            "/society", "/society/",
            "/culture", "/culture/",
        ]

        valid_urls = set()
        base_url = website["url"]
        domain = website["domain"]

        for path in common_news_paths:
            if len(valid_urls) >= 100:
                break
                
            try:
                target_url = base_url + path
                print(f"    访问 {target_url}...")
                
                response = self.session.get(target_url, timeout=10)
                response.encoding = "utf-8"
                html = response.text

                soup = BeautifulSoup(html, "lxml")

                all_links = soup.find_all("a", href=True)

                for link in all_links:
                    href = link.get("href", "")
                    full_url = self._normalize_url(href, target_url)

                    if full_url:
                        if domain in full_url:
                            if self._is_likely_article_url(full_url, domain):
                                valid_urls.add(full_url)
                
                print(f"      找到 {len(valid_urls)} 个可能的文章链接")
                
            except Exception as e:
                print(f"      [警告] 访问失败: {e}")
                continue

        cutoff_date = datetime.now() - timedelta(days=days_back)

        processed = 0
        max_to_check = min(len(valid_urls), 50)
        
        for url in list(valid_urls)[:max_to_check]:
            if len(articles) >= max_articles:
                break

            processed += 1

            try:
                article = self._fetch_article_simple(url, cutoff_date)
                if article:
                    relevance = self._calculate_relevance(article, keywords)
                    if relevance > 0.03:
                        article["relevance"] = relevance
                        article["source_website"] = website["name"]
                        articles.append(article)
                        print(f"      [相关] {article.get('title', '')[:30]}... (相关度: {relevance:.1%})")
            except Exception as e:
                continue

        return articles

    def _deduplicate_articles(self, articles: List[Dict]) -> List[Dict]:
        """
        去重文章列表

        Args:
            articles: 文章列表

        Returns:
            去重后的文章列表
        """
        if not articles:
            return articles

        seen_titles = set()
        seen_urls = set()
        unique_articles = []

        for article in articles:
            title = article.get("title", "").strip()
            url = article.get("url", "").strip()

            if not title or not url:
                continue

            title_lower = title.lower()
            if title_lower in seen_titles:
                continue
            if url in seen_urls:
                continue

            seen_titles.add(title_lower)
            seen_urls.add(url)
            unique_articles.append(article)

        return unique_articles

    def _extract_base_domain(self, url: str) -> str:
        """
        从URL中提取基础域名

        Args:
            url: URL

        Returns:
            基础域名
        """
        if not url:
            return ""

        parsed = urlparse(url)
        domain = parsed.netloc

        if domain.startswith("www."):
            domain = domain[4:]

        return domain

    def _search_from_same_domain(
        self,
        domain: str,
        exclude_url: str,
        keywords: List[str],
        max_articles: int,
        days_back: int
    ) -> List[Dict]:
        """
        从相同域名搜索相关文章

        Args:
            domain: 域名
            exclude_url: 要排除的URL（原始文章）
            keywords: 关键词列表
            max_articles: 最大文章数
            days_back: 回溯天数

        Returns:
            相关文章列表
        """
        articles = []

        if not domain:
            return articles

        base_url = f"https://{domain}"
        
        common_news_paths = [
            "",
            "/politics", "/politics/", "/politics/index.html",
            "/world", "/world/", "/world/index.html",
            "/fortune", "/fortune/", "/fortune/index.html",
            "/tech", "/tech/", "/tech/index.html",
            "/sports", "/sports/", "/sports/index.html",
            "/entertainment", "/entertainment/", "/entertainment/index.html",
            "/society", "/society/", "/society/index.html",
            "/culture", "/culture/", "/culture/index.html",
            "/education", "/education/", "/education/index.html",
            "/military", "/military/", "/military/index.html",
        ]

        valid_urls = set()
        
        for path in common_news_paths:
            if len(valid_urls) >= 200:
                break
                
            try:
                target_url = base_url + path
                print(f"  正在从 {target_url} 提取链接...")
                
                response = self.session.get(target_url, timeout=15)
                response.encoding = "utf-8"
                html = response.text

                soup = BeautifulSoup(html, "lxml")

                all_links = soup.find_all("a", href=True)

                for link in all_links:
                    href = link.get("href", "")
                    full_url = self._normalize_url(href, target_url)

                    if full_url and full_url != exclude_url:
                        if domain in full_url:
                            if self._is_likely_article_url(full_url, domain):
                                valid_urls.add(full_url)
                
                print(f"  从 {target_url} 找到 {len(valid_urls)} 个有效链接")
                
            except Exception as e:
                print(f"  [警告] 从 {target_url} 提取链接失败: {e}")
                continue

        print(f"\n  总共找到 {len(valid_urls)} 个可能的文章链接")

        cutoff_date = datetime.now() - timedelta(days=days_back)
        print(f"  截止日期: {cutoff_date.strftime('%Y-%m-%d')} (近 {days_back} 天)\n")

        processed = 0
        max_to_check = min(len(valid_urls), 200)
        
        for url in list(valid_urls)[:max_to_check]:
            if len(articles) >= max_articles:
                break

            processed += 1
            if processed % 20 == 0:
                print(f"  已检查 {processed}/{max_to_check} 个链接，已找到 {len(articles)} 篇相关文章...")

            try:
                article = self._fetch_article_simple(url, cutoff_date)
                if article:
                    relevance = self._calculate_relevance(article, keywords)
                    print(f"      [相关度检查] 标题: {article.get('title', '')[:40]}..., 相关度: {relevance:.1%}")
                    if relevance > 0.05:
                        article["relevance"] = relevance
                        articles.append(article)
                        print(f"    [相关] {article.get('title', '')[:40]}... (相关度: {relevance:.1%})")
                    else:
                        print(f"    [跳过] 相关度太低: {article.get('title', '')[:40]}... (相关度: {relevance:.1%})")
            except Exception as e:
                print(f"    [错误] 检查链接失败: {url[:50]}..., 错误: {e}")
                continue

        print(f"\n  搜索完成！总共检查了 {processed} 个链接，找到 {len(articles)} 篇相关文章")
        return articles
    
    def _is_likely_article_url(self, url: str, domain: str) -> bool:
        """
        检查URL是否可能是文章URL

        Args:
            url: URL
            domain: 域名

        Returns:
            是否可能是文章URL
        """
        if not url:
            return False
        
        exclude_patterns = [
            r"/index\.(html?|htm)$",
            r"/$",
            r"#",
            r"\.css$", r"\.js$", r"\.jpg$", r"\.png$", r"\.gif$",
            r"\.pdf$", r"\.doc$", r"\.xls$", r"\.zip$",
            r"/photo/", r"/video/", r"/slide/", r"/live/",
            r"/special/", r"/zt/", r"/zt_",
            r"/downloads/",
        ]
        
        for pattern in exclude_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return False
        
        article_patterns = [
            r'/\d{4}-\d{2}-\d{2}/',
            r'/\d{8}/',
            r'/\d{4}-\d{2}/\d{1,2}/',
            r'/c_[a-f0-9-]+/',
            r'/c_\d+_\d+\.html?$',
            r'/content_\d+\.html?$',
            r'_[a-f0-9]{32}/',
        ]
        
        for pattern in article_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return True
        
        if re.search(r'\.html?$', url, re.IGNORECASE):
            path_parts = urlparse(url).path.split('/')
            if len(path_parts) >= 3:
                return True
        
        return False

    def _normalize_url(self, href: str, base_url: str) -> Optional[str]:
        """
        标准化URL

        Args:
            href: 原始链接
            base_url: 基础URL

        Returns:
            标准化后的URL
        """
        if not href:
            return None

        href = href.strip()

        if href.startswith("http://") or href.startswith("https://"):
            return href

        if href.startswith("//"):
            return "https:" + href

        if href.startswith("javascript:"):
            return None

        if href.startswith("mailto:"):
            return None

        if href.startswith("tel:"):
            return None

        try:
            from urllib.parse import urljoin
            full_url = urljoin(base_url, href)
            return full_url
        except Exception as e:
            print(f"    [URL标准化警告] 无法标准化URL: {href}, 错误: {e}")
            return None

    def _fetch_article_simple(self, url: str, cutoff_date: datetime) -> Optional[Dict]:
        """
        简单获取文章信息

        Args:
            url: 文章URL
            cutoff_date: 截止日期

        Returns:
            文章信息
        """
        try:
            response = self.session.get(url, timeout=10)
            response.encoding = "utf-8"
            html = response.text

            soup = BeautifulSoup(html, "lxml")

            title = self._extract_title_simple(soup)
            if not title:
                return None

            publish_time = self._extract_publish_time_simple(soup, url)

            if publish_time:
                is_within_days = self._is_date_within_range(publish_time, cutoff_date)
                if not is_within_days:
                    print(f"      [日期过滤] 文章日期不在范围内，跳过: {title[:40]}...")
                    return None
            else:
                print(f"      [日期跳过] 无法提取日期，默认保留: {title[:40]}...")

            content = self._extract_content_simple(soup)
            preview = content[:200] if content else ""
            if len(preview) < len(content) if content else 0:
                preview += "..."

            return {
                "url": url,
                "title": title,
                "content": content,
                "preview": preview,
                "publish_time": publish_time,
            }

        except Exception as e:
            print(f"      [获取失败] 无法获取文章: {url[:60]}..., 错误: {e}")
            return None

    def _extract_title_simple(self, soup: BeautifulSoup) -> Optional[str]:
        """
        简单提取标题

        Args:
            soup: BeautifulSoup对象

        Returns:
            标题
        """
        title_selectors = [
            "h1", "h1.title", "h1#title", ".article-title", ".news-title",
        ]

        for selector in title_selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    title = element.get_text(strip=True)
                    if title and len(title) > 5 and len(title) < 200:
                        return title
            except Exception:
                continue

        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"].strip()

        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True)
            if " - " in title:
                parts = title.split(" - ")
                if len(parts) > 1:
                    return parts[0].strip()
            return title

        return None

    def _extract_publish_time_simple(self, soup: BeautifulSoup, url: str) -> Optional[str]:
        """
        简单提取发布时间

        Args:
            soup: BeautifulSoup对象
            url: URL

        Returns:
            发布时间
        """
        time_patterns = [
            r"\d{4}年\d{1,2}月\d{1,2}日",
            r"\d{4}-\d{2}-\d{2}",
            r"\d{4}/\d{2}/\d{2}",
            r"\d{4}\.\d{1,2}\.\d{1,2}",
        ]

        meta_selectors = [
            ("meta", {"property": "article:published_time"}, "content"),
            ("meta", {"name": "publishdate"}, "content"),
            ("meta", {"name": "pubdate"}, "content"),
            ("meta", {"name": "date"}, "content"),
            ("meta", {"property": "og:published_time"}, "content"),
        ]

        for tag, attrs, attr_name in meta_selectors:
            try:
                meta_time = soup.find(tag, attrs)
                if meta_time and meta_time.get(attr_name):
                    time_str = meta_time[attr_name]
                    for pattern in time_patterns:
                        match = re.search(pattern, time_str)
                        if match:
                            normalized = self._normalize_time(match.group())
                            print(f"      [时间提取] 从Meta标签提取到时间: {normalized}")
                            return normalized
            except Exception:
                continue

        url_patterns = [
            (r'(\d{4})-(\d{2})-(\d{2})', r'\1-\2-\3'),
            (r'(\d{4})/(\d{2})/(\d{2})', r'\1-\2-\3'),
            (r'(\d{4})(\d{2})(\d{2})', r'\1-\2-\3'),
        ]

        for pattern, replacement in url_patterns:
            match = re.search(pattern, url)
            if match:
                try:
                    date_str = re.sub(pattern, replacement, match.group())
                    print(f"      [时间提取] 从URL提取到时间: {date_str}")
                    return date_str
                except Exception:
                    continue

        time_selectors = [
            ".pub-time", ".publish-time", ".pubtime", ".publish-time",
            ".article-time", ".news-time", ".time",
            "#pubtime", "#publishTime", "#article-time",
            "[class*='pub-time']", "[class*='publish-time']",
            "[class*='date']", "[id*='date']",
        ]

        for selector in time_selectors:
            try:
                elements = soup.select(selector)
                for elem in elements:
                    text = elem.get_text(strip=True)
                    if text:
                        for pattern in time_patterns:
                            match = re.search(pattern, text)
                            if match:
                                normalized = self._normalize_time(match.group())
                                print(f"      [时间提取] 从元素 '{selector}' 提取到时间: {normalized}")
                                return normalized
            except Exception:
                continue

        page_text = soup.get_text()
        for pattern in time_patterns:
            match = re.search(pattern, page_text)
            if match:
                normalized = self._normalize_time(match.group())
                print(f"      [时间提取] 从页面文本提取到时间: {normalized}")
                return normalized

        print(f"      [时间提取] 未能提取到时间，URL: {url[:60]}...")
        return None

    def _normalize_time(self, time_str: str) -> str:
        """
        标准化时间格式

        Args:
            time_str: 原始时间字符串

        Returns:
            标准化后的时间
        """
        time_str = time_str.replace("年", "-").replace("月", "-").replace("日", "")
        time_str = time_str.replace("/", "-").replace(".", "-")
        return time_str.strip()

    def _is_date_within_range(self, date_str: str, cutoff_date: datetime) -> bool:
        """
        检查日期是否在范围内

        Args:
            date_str: 日期字符串
            cutoff_date: 截止日期

        Returns:
            是否在范围内
        """
        if not date_str:
            print(f"    [日期检查] 日期为空，跳过")
            return False

        try:
            if " " in date_str:
                date_part = date_str.split(" ")[0]
            else:
                date_part = date_str[:10]

            article_date = datetime.strptime(date_part, "%Y-%m-%d")
            is_within = article_date >= cutoff_date
            print(f"    [日期检查] 文章日期: {date_part}, 截止日期: {cutoff_date.strftime('%Y-%m-%d')}, 是否在范围内: {is_within}")
            return is_within
        except ValueError as e:
            print(f"    [日期检查] 日期解析失败: {date_str}, 错误: {e}")
            return False

    def _extract_content_simple(self, soup: BeautifulSoup) -> str:
        """
        简单提取内容

        Args:
            soup: BeautifulSoup对象

        Returns:
            内容
        """
        content_selectors = [
            ".article-content", ".content", "#content", ".detail-content",
            ".news-content", ".article-body", ".post-content",
        ]

        for selector in content_selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    paragraphs = []
                    for p in element.find_all("p"):
                        text = p.get_text(strip=True)
                        if text and len(text) > 10:
                            paragraphs.append(text)

                    if paragraphs:
                        return "\n".join(paragraphs)
            except Exception:
                continue

        all_paragraphs = []
        for p in soup.find_all("p"):
            text = p.get_text(strip=True)
            if text and len(text) > 20:
                all_paragraphs.append(text)

        if all_paragraphs:
            return "\n".join(all_paragraphs[:10])

        return ""

    def _calculate_relevance(self, article: Dict, keywords: List[str]) -> float:
        """
        计算文章相关性

        Args:
            article: 文章信息
            keywords: 关键词列表

        Returns:
            相关度 (0-1)
        """
        title = article.get("title", "")
        content = article.get("content", "")

        combined_text = f"{title} {content[:500] if content else ''}"

        if not keywords:
            return 0.3

        exact_matches = 0
        partial_matches = 0
        title_matches = 0

        for keyword in keywords:
            if keyword in combined_text:
                exact_matches += 1
                if keyword in title:
                    title_matches += 1
            else:
                for char in keyword:
                    if char in combined_text:
                        partial_matches += 0.1
                        break

        if exact_matches == 0 and partial_matches == 0:
            return 0.05

        base_relevance = 0.0
        
        if exact_matches > 0:
            base_relevance = exact_matches / len(keywords) * 0.7
        elif partial_matches > 0:
            base_relevance = min(partial_matches / len(keywords) * 0.3, 0.3)
        
        if title_matches > 0:
            base_relevance += title_matches * 0.1

        if len(keywords) >= 1:
            for keyword in keywords[:1]:
                if keyword in title:
                    base_relevance += 0.15

        if content and len(content) > 100:
            base_relevance += 0.05

        final_relevance = min(base_relevance, 1.0)
        
        print(f"      [相关度计算] 精确匹配: {exact_matches}/{len(keywords)}, 部分匹配: {partial_matches:.1f}, 标题匹配: {title_matches}, 最终相关度: {final_relevance:.1%}")
        
        return final_relevance

    def _filter_by_relevance(
        self,
        articles: List[Dict],
        keywords: List[str],
        max_articles: int
    ) -> List[Dict]:
        """
        按相关度过滤文章

        Args:
            articles: 文章列表
            keywords: 关键词列表
            max_articles: 最大文章数

        Returns:
            过滤后的文章列表
        """
        if not articles:
            return []

        sorted_articles = sorted(
            articles,
            key=lambda x: x.get("relevance", 0),
            reverse=True
        )

        return sorted_articles[:max_articles]

    def generate_development_summary(
        self,
        related_articles: List[Dict],
        original_title: str
    ) -> Optional[str]:
        """
        生成发展脉络分析

        Args:
            related_articles: 相关文章列表
            original_title: 原始文章标题

        Returns:
            发展脉络分析文本
        """
        if not related_articles:
            print("\n[深度探索] 没有相关文章，使用原始标题进行分析...")
            return self._generate_summary_from_title(original_title)

        print(f"\n[深度探索] 正在分析 {len(related_articles)} 篇相关文章的发展脉络...")

        articles_content = []
        sorted_articles = sorted(
            related_articles,
            key=lambda x: x.get("publish_time", "") or "",
            reverse=False
        )

        for i, article in enumerate(sorted_articles, 1):
            title = article.get("title", "无标题")
            content = article.get("content", "")
            publish_time = article.get("publish_time", "未知时间")

            articles_content.append(
                f"【第{i}篇 - {publish_time}】\n"
                f"标题: {title}\n"
                f"内容: {content[:400] if content else '无内容'}\n"
            )

        prompt = DEEP_EXPLORE_PROMPT.format(
            articles_content="\n".join(articles_content)
        )

        try:
            response = self._call_api_for_summary(prompt)
            if response:
                print("  [成功] 发展脉络分析完成")
                return response.strip()
        except Exception as e:
            print(f"  [失败] 生成发展脉络分析失败: {e}")

        return None

    def _generate_summary_from_title(self, title: str) -> Optional[str]:
        """
        根据标题生成虚拟分析（当没有找到相关文章时）

        Args:
            title: 文章标题

        Returns:
            分析文本
        """
        prompt = f"""你是一位专业的新闻分析师。请根据以下新闻标题，分析这个事件可能的发展脉络和背景。

新闻标题：{title}

请从以下几个方面进行分析：
1. 事件可能的背景与起因
2. 可能涉及的主要参与方
3. 事件可能的发展趋势
4. 潜在的影响和意义

请用清晰、有条理的方式呈现分析结果，语言简洁明了。直接输出分析内容。

注意：由于没有找到相关的历史新闻，这是基于标题的推测性分析，请在分析开头注明这一点。
字数控制在300-500字左右。
"""

        try:
            response = self._call_api_for_summary(prompt)
            if response:
                return response.strip()
        except Exception as e:
            print(f"  [失败] 生成分析失败: {e}")

        return None

    def _call_api_for_summary(self, prompt: str) -> Optional[str]:
        """
        调用API生成摘要

        Args:
            prompt: 提示词

        Returns:
            API响应内容
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位专业的新闻分析师，擅长分析新闻事件的发展脉络和深层影响。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 1500,
        }

        url = f"{self.base_url.rstrip('/')}/chat/completions"

        last_exception = None
        for attempt in range(self.max_retries):
            try:
                print(f"  [API调用] 尝试 {attempt + 1}/{self.max_retries}...")
                response = self.session.post(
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
                print(f"  [API超时] 第 {attempt + 1} 次调用超时")
                if attempt < self.max_retries - 1:
                    print(f"  [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
            except requests.exceptions.RequestException as e:
                last_exception = e
                print(f"  [API失败] 第 {attempt + 1} 次调用失败: {e}")
                if attempt < self.max_retries - 1:
                    print(f"  [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)

        print(f"  [API最终失败] 所有 {self.max_retries} 次尝试均失败")
        return None
