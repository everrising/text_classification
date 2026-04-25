import re
from datetime import datetime
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional, Set

import requests
from bs4 import BeautifulSoup


class UniversalCrawler:
    """通用网站爬虫类，支持爬取任意网站"""

    def __init__(self, base_url: str = None):
        """
        初始化通用爬虫

        Args:
            base_url: 网站的基础URL，如果不提供则在爬取时动态确定
        """
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })

        self.base_url = base_url
        self.today_str = datetime.now().strftime("%Y-%m-%d")
        self.today_short = datetime.now().strftime("%Y%m%d")

        self.visited_urls: Set[str] = set()

    def get_page(self, url: str, timeout: int = 15) -> Optional[str]:
        """
        获取页面内容

        Args:
            url: 页面URL
            timeout: 超时时间（秒）

        Returns:
            页面HTML内容，如果获取失败返回None
        """
        try:
            response = self.session.get(url, timeout=timeout)
            response.encoding = "utf-8"
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"获取页面失败: {url}, 错误: {e}")
            return None

    def extract_links_from_page(self, url: str, max_links: int = 50) -> List[str]:
        """
        从指定页面提取文章链接

        Args:
            url: 页面URL
            max_links: 最大提取链接数

        Returns:
            提取到的链接列表
        """
        links = set()

        print(f"正在从 {url} 获取链接...")
        html = self.get_page(url)
        if not html:
            return []

        soup = BeautifulSoup(html, "lxml")

        parsed_base = urlparse(url)
        base_domain = parsed_base.netloc

        for a_tag in soup.find_all("a", href=True):
            if len(links) >= max_links:
                break

            href = a_tag["href"]
            full_url = self._normalize_url(href, url)

            if full_url and self._is_valid_article_url(full_url, base_domain):
                if full_url not in self.visited_urls:
                    links.add(full_url)

        return list(links)

    def extract_links_from_website(self, website_url: str, max_links_per_page: int = 50, max_pages: int = 3) -> List[str]:
        """
        从网站提取文章链接，会尝试从首页和可能的频道页提取

        Args:
            website_url: 网站URL
            max_links_per_page: 每页最大提取链接数
            max_pages: 最大处理页数

        Returns:
            提取到的所有链接列表
        """
        all_links = set()

        home_links = self.extract_links_from_page(website_url, max_links_per_page)
        all_links.update(home_links)
        print(f"从首页获取到 {len(home_links)} 个链接")

        potential_channels = self._find_potential_channels(website_url)
        pages_processed = 1

        for channel_url in potential_channels:
            if pages_processed >= max_pages:
                break

            channel_links = self.extract_links_from_page(channel_url, max_links_per_page)
            new_links = set(channel_links) - all_links
            all_links.update(channel_links)
            print(f"从频道页 {channel_url} 获取到 {len(new_links)} 个新链接")

            pages_processed += 1

        return list(all_links)

    def _find_potential_channels(self, website_url: str) -> List[str]:
        """
        尝试查找网站的潜在频道页面

        Args:
            website_url: 网站URL

        Returns:
            潜在频道页面URL列表
        """
        channels = []
        parsed = urlparse(website_url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"

        common_channel_paths = [
            "/news", "/news/", "/news/index.html",
            "/politics", "/politics/",
            "/world", "/world/",
            "/economy", "/economy/", "/finance", "/finance/",
            "/tech", "/tech/", "/technology", "/technology/",
            "/sports", "/sports/",
            "/culture", "/culture/",
            "/entertainment", "/entertainment/",
            "/society", "/society/",
            "/mil", "/mil/", "/military", "/military/",
            "/edu", "/edu/", "/education", "/education/",
            "/health", "/health/",
            "/travel", "/travel/",
        ]

        for path in common_channel_paths:
            channel_url = base_url + path
            channels.append(channel_url)

        return channels

    def _normalize_url(self, href: str, base_url: str) -> Optional[str]:
        """
        标准化URL

        Args:
            href: 原始链接
            base_url: 基础URL

        Returns:
            标准化后的完整URL，如果无效返回None
        """
        if not href:
            return None

        if href.startswith("http://") or href.startswith("https://"):
            return href

        if href.startswith("//"):
            return "https:" + href

        if href.startswith("/"):
            parsed = urlparse(base_url)
            return f"{parsed.scheme}://{parsed.netloc}{href}"

        if re.match(r'^\d{8}/', href):
            parsed = urlparse(base_url)
            return f"{parsed.scheme}://{parsed.netloc}/{href}"

        return urljoin(base_url, href)

    def _is_valid_article_url(self, url: str, base_domain: str = None) -> bool:
        """
        判断是否为有效的文章URL

        Args:
            url: 待检查的URL
            base_domain: 基础域名（可选），如果提供则只接受同一域名的链接

        Returns:
            是否为有效文章URL
        """
        if not url.startswith("http"):
            return False

        if base_domain:
            parsed_url = urlparse(url)
            if base_domain not in parsed_url.netloc:
                return False

        exclude_patterns = [
            r"/photo/",
            r"/video/",
            r"/slide/",
            r"/live/",
            r"/special/",
            r"/zt/",
            r"/zt_",
            r"/downloads/",
            r"#",
            r"\.pdf$",
            r"\.doc$",
            r"\.xls$",
            r"\.zip$",
            r"\.jpg$",
            r"\.jpeg$",
            r"\.png$",
            r"\.gif$",
            r"\.bmp$",
            r"\.webp$",
            r"\.css$",
            r"\.js$",
            r"\.xml$",
            r"\.txt$",
            r"\.ico$",
            r"\.svg$",
            r"/index\.(html?|htm)$",
            r"/index_\d+\.(html?|htm)$",
            r"/home\.(html?|htm)$",
            r"/default\.(html?|htm)$",
        ]

        for pattern in exclude_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return False

        if re.search(r'/\d{4}-\d{2}-\d{2}/', url):
            return True

        if re.search(r'/\d{8}/', url):
            return True

        if re.search(r'/\d{4}-\d{2}/\d{1,2}/', url):
            return True

        if re.search(r'/article/', url, re.IGNORECASE):
            return True

        if re.search(r'/content/', url, re.IGNORECASE):
            return True

        if re.search(r'/news/\d+', url):
            return True

        if re.search(r'/c_[a-f0-9-]+/c\.html$', url, re.IGNORECASE):
            return True

        if re.search(r'/c_\d+_\d+\.html?$', url):
            return True

        if re.search(r'/content_\d+\.html?$', url):
            return True

        if re.search(r'/c_\d+\.html?$', url):
            return True

        if re.search(r'_[a-f0-9]{32}/c\.html$', url, re.IGNORECASE):
            return True

        if re.search(r'\.html?$', url) and not re.search(r'/index\.', url):
            path_parts = urlparse(url).path.split('/')
            if len(path_parts) > 2:
                filename = path_parts[-1]
                if filename and not filename.startswith('index'):
                    return True

        return False

    def fetch_article(self, url: str) -> Optional[Dict]:
        """
        抓取单篇文章

        Args:
            url: 文章URL

        Returns:
            包含文章信息的字典，如果抓取失败返回None
            字典格式：
            {
                "url": "文章URL",
                "title": "文章标题",
                "content": "文章正文内容",
                "publish_time": "发布时间",
                "is_today": 是否为今日文章
            }
        """
        html = self.get_page(url)
        if not html:
            return None

        soup = BeautifulSoup(html, "lxml")

        title = self._extract_title(soup)
        content = self._extract_content(soup)
        publish_time = self._extract_publish_time(soup, url)

        if not title:
            return None

        if not content:
            content = title

        is_today = self._is_today_article(publish_time, url)

        self.visited_urls.add(url)

        return {
            "url": url,
            "title": title,
            "content": content,
            "publish_time": publish_time,
            "is_today": is_today,
        }

    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """
        提取文章标题

        Args:
            soup: BeautifulSoup对象

        Returns:
            文章标题，如果提取失败返回None
        """
        title_selectors = [
            "h1.title",
            "h1#title",
            "h1.article-title",
            ".h-title h1",
            ".headline h1",
            ".title h1",
            "h1",
            ".page-title",
            ".article-header h1",
            ".news-title h1",
            ".content-title h1",
        ]

        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if title and len(title) > 2 and len(title) < 200:
                    title = re.sub(r'\s+', ' ', title)
                    return title

        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            title = og_title["content"].strip()
            if title and len(title) > 2:
                return title

        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True)
            if title and len(title) > 2:
                title = re.sub(r'\s+', ' ', title)
                return title

        return None

    def _extract_content(self, soup: BeautifulSoup) -> Optional[str]:
        """
        提取文章正文

        Args:
            soup: BeautifulSoup对象

        Returns:
            文章正文内容，如果提取失败返回None
        """
        content_selectors = [
            "#p-detail",
            "#detail",
            ".article-content",
            ".content",
            "#content",
            ".detail-content",
            ".article-detail",
            ".text-detail",
            ".main-content",
            "#detail-content",
            ".news-content",
            ".article-body",
            ".post-content",
            ".entry-content",
            ".article-text",
        ]

        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                for tag in element.find_all(["script", "style", "iframe", "nav", "footer", "aside", "header"]):
                    tag.decompose()

                paragraphs = []
                for p in element.find_all("p"):
                    text = p.get_text(strip=True)
                    if text and len(text) > 5:
                        paragraphs.append(text)

                if paragraphs:
                    return "\n".join(paragraphs)

        all_paragraphs = []
        for p in soup.find_all("p"):
            parent_classes = []
            parent = p.parent
            while parent:
                if parent.get("class"):
                    parent_classes.extend(parent.get("class"))
                if parent.get("id"):
                    parent_classes.append(parent.get("id"))
                parent = parent.parent

            exclude_classes = ["nav", "footer", "aside", "header", "sidebar", "menu", "related", "recommend", "comment", "comments"]
            should_skip = False
            for cls in exclude_classes:
                if any(cls in str(pc).lower() for pc in parent_classes):
                    should_skip = True
                    break

            if should_skip:
                continue

            text = p.get_text(strip=True)
            if text and len(text) > 20:
                all_paragraphs.append(text)

        if all_paragraphs:
            return "\n".join(all_paragraphs[:50])

        return None

    def _extract_publish_time(self, soup: BeautifulSoup, url: str) -> Optional[str]:
        """
        提取发布时间

        Args:
            soup: BeautifulSoup对象
            url: 文章URL

        Returns:
            发布时间字符串，如果提取失败返回None
        """
        time_patterns = [
            r"\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}:\d{1,2}",
            r"\d{4}-\d{2}-\d{2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}/\d{2}/\d{2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}年\d{1,2}月\d{1,2}日",
            r"\d{4}-\d{2}-\d{2}",
            r"\d{4}/\d{2}/\d{2}",
        ]

        time_selectors = [
            ".time",
            ".publish-time",
            "#publish-time",
            ".article-time",
            ".source-time",
            ".info-time",
            ".date-time",
            ".post-time",
            ".news-time",
            ".create-time",
            ".update-time",
        ]

        page_text = soup.get_text()

        for pattern in time_patterns:
            match = re.search(pattern, page_text)
            if match:
                return self._normalize_time(match.group())

        for selector in time_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text(strip=True)
                for pattern in time_patterns:
                    match = re.search(pattern, text)
                    if match:
                        return self._normalize_time(match.group())

        meta_time = soup.find("meta", property="article:published_time")
        if meta_time and meta_time.get("content"):
            time_str = meta_time["content"]
            match = re.search(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', time_str)
            if match:
                return match.group().replace('T', ' ')
            match = re.search(r'\d{4}-\d{2}-\d{2}', time_str)
            if match:
                return match.group() + " 00:00"

        og_time = soup.find("meta", property="og:time")
        if og_time and og_time.get("content"):
            time_str = og_time["content"]
            match = re.search(r'\d{4}-\d{2}-\d{2}', time_str)
            if match:
                return match.group() + " 00:00"

        return None

    def _normalize_time(self, time_str: str) -> str:
        """
        标准化时间格式

        Args:
            time_str: 原始时间字符串

        Returns:
            标准化后的时间字符串
        """
        time_str = time_str.replace("年", "-").replace("月", "-").replace("日", " ")
        time_str = time_str.replace("/", "-")
        return time_str.strip()

    def _is_today_article(self, publish_time: str, url: str) -> bool:
        """
        判断是否为今日文章

        Args:
            publish_time: 发布时间
            url: 文章URL

        Returns:
            是否为今日文章
        """
        if publish_time:
            if self.today_str in publish_time:
                return True

            try:
                if " " in publish_time:
                    date_part = publish_time.split(" ")[0]
                else:
                    date_part = publish_time[:10]

                article_date = datetime.strptime(date_part, "%Y-%m-%d")
                return article_date.date() == datetime.now().date()
            except ValueError:
                pass

        if self.today_short in url:
            return True

        if self.today_str in url:
            return True

        return False

    def crawl_articles(self, website_url: str, max_articles: int = 15, filter_today: bool = True) -> List[Dict]:
        """
        爬取网站文章

        Args:
            website_url: 网站URL
            max_articles: 最大爬取文章数
            filter_today: 是否只爬取今日文章

        Returns:
            爬取到的文章列表
        """
        print("="*60)
        print(f"  开始爬取网站: {website_url}")
        print("="*60)

        print("\n[步骤 1/3] 从网站获取文章链接...")
        all_links = self.extract_links_from_website(website_url)
        print(f"共获取到 {len(all_links)} 个链接")

        if not all_links:
            print("\n警告: 未获取到任何文章链接")
            return []

        print(f"\n[步骤 2/3] 开始抓取文章内容...")
        articles = []
        processed = 0

        for url in all_links:
            if len(articles) >= max_articles:
                break

            processed += 1
            if processed % 5 == 0:
                print(f"已处理 {processed}/{len(all_links)} 个链接...")

            article = self.fetch_article(url)
            if article:
                if filter_today:
                    if article.get("is_today"):
                        articles.append(article)
                        title = article['title'][:30]
                        if len(article['title']) > 30:
                            title += "..."
                        print(f"  [找到今日文章] {title}")
                else:
                    articles.append(article)
                    title = article['title'][:30]
                    if len(article['title']) > 30:
                        title += "..."
                    print(f"  [抓取文章] {title}")

        print(f"\n{'='*60}")
        print(f"  抓取完成: 共找到 {len(articles)} 篇文章")
        print(f"{'='*60}")

        return articles
