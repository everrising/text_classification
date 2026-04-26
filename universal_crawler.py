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
            "Referer": "",
        })

        self.base_url = base_url
        self.base_domain = self._extract_base_domain(base_url) if base_url else None
        self.today_str = datetime.now().strftime("%Y-%m-%d")
        self.today_short = datetime.now().strftime("%Y%m%d")

        self.visited_urls: Set[str] = set()
        self.debug_mode = True

    def _extract_base_domain(self, url: str) -> str:
        """
        从URL中提取基础域名（不含www前缀）

        Args:
            url: 完整URL

        Returns:
            基础域名，如 "people.com.cn"
        """
        if not url:
            return ""

        parsed = urlparse(url)
        domain = parsed.netloc

        if domain.startswith("www."):
            domain = domain[4:]

        return domain

    def _log(self, message: str):
        """
        调试日志输出

        Args:
            message: 日志消息
        """
        if self.debug_mode:
            print(f"[DEBUG] {message}")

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
        self._log(f"开始提取页面链接: {url}")

        html = self.get_page(url)
        if not html:
            self._log(f"无法获取页面内容: {url}")
            return []

        soup = BeautifulSoup(html, "lxml")

        all_a_tags = soup.find_all("a", href=True)
        self._log(f"页面中共找到 {len(all_a_tags)} 个链接")

        domain_to_use = self.base_domain
        if not domain_to_use:
            parsed_base = urlparse(url)
            domain_to_use = self._extract_base_domain(url)
            self._log(f"使用动态提取的域名: {domain_to_use}")
        else:
            self._log(f"使用初始化时设置的域名: {domain_to_use}")

        valid_count = 0
        invalid_count = 0

        for a_tag in all_a_tags:
            if len(links) >= max_links:
                self._log(f"已达到最大链接数 {max_links}，停止提取")
                break

            href = a_tag["href"]
            full_url = self._normalize_url(href, url)

            if full_url:
                if self._is_valid_article_url(full_url, domain_to_use):
                    if full_url not in self.visited_urls:
                        links.add(full_url)
                        valid_count += 1
                        self._log(f"有效链接: {full_url}")
                else:
                    invalid_count += 1

        self._log(f"页面链接提取完成: 有效={valid_count}, 无效={invalid_count}")
        print(f"从页面提取到 {len(links)} 个有效文章链接")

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
            self._log(f"URL无效（非http协议）: {url}")
            return False

        if base_domain:
            parsed_url = urlparse(url)
            url_domain = parsed_url.netloc

            if url_domain.startswith("www."):
                url_domain = url_domain[4:]

            if base_domain not in url_domain:
                self._log(f"域名不匹配: 基础域名={base_domain}, URL域名={url_domain}")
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
                self._log(f"URL被排除模式过滤: {url}, 模式: {pattern}")
                return False

        article_patterns = [
            r'/\d{4}-\d{2}-\d{2}/',
            r'/\d{8}/',
            r'/\d{4}-\d{2}/\d{1,2}/',
            r'/\d{4}/\d{2}/\d{2}/',
            r'/article/',
            r'/content/',
            r'/news/\d+',
            r'/detail/',
            r'/show/',
            r'/view/',
            r'/read/',
            r'/story/',
            r'/feature/',
            r'/report/',
            r'/coverage/',
            r'/analysis/',
            r'/comment/',
            r'/opinion/',
            r'/editorial/',
            r'/interview/',
            r'/profile/',
            r'/investigation/',
            r'/breaking/',
            r'/exclusive/',
            r'/c_[a-f0-9-]+/c\.html$',
            r'/c_\d+_\d+\.html?$',
            r'/content_\d+\.html?$',
            r'/c_\d+\.html?$',
            r'_[a-f0-9]{32}/c\.html$',
            r'_\d+\.html?$',
            r'-\d+\.html?$',
        ]

        for pattern in article_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                self._log(f"URL匹配文章模式: {url}, 模式: {pattern}")
                return True

        if re.search(r'\.html?$', url) and not re.search(r'/index\.', url):
            path_parts = urlparse(url).path.split('/')
            if len(path_parts) > 2:
                filename = path_parts[-1]
                if filename and not filename.startswith('index'):
                    self._log(f"URL通过通用HTML检查: {url}")
                    return True

        path = urlparse(url).path
        if path and path != '/' and '.' not in path.split('/')[-1]:
            path_parts = path.split('/')
            if len(path_parts) >= 3:
                for part in path_parts:
                    if re.match(r'^\d+$', part) and len(part) >= 4:
                        self._log(f"URL通过路径数字检查: {url}")
                        return True
                    if re.match(r'^[a-z0-9-]{10,}$', part, re.IGNORECASE):
                        self._log(f"URL通过路径长字符串检查: {url}")
                        return True

        self._log(f"URL未通过任何检查，被拒绝: {url}")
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
        self._log("开始提取文章标题...")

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
            ".art-title h1",
            ".g-article h1",
            ".m-article h1",
            "[class*='title'] h1",
            "[id*='title'] h1",
            "h2.title",
            "h2#title",
            ".head-title",
            ".main-title",
            ".news_title",
            ".article_title",
            ".content_title",
            "[class*='Title']",
            "[id*='Title']",
        ]

        for selector in title_selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    title = element.get_text(strip=True)
                    if title and len(title) > 2 and len(title) < 200:
                        title = re.sub(r'\s+', ' ', title)
                        self._log(f"通过选择器 '{selector}' 提取到标题: {title[:30]}...")
                        return title
            except Exception as e:
                self._log(f"选择器 '{selector}' 执行出错: {e}")
                continue

        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            title = og_title["content"].strip()
            if title and len(title) > 2:
                self._log(f"通过 og:title 元标签提取到标题: {title[:30]}...")
                return title

        twitter_title = soup.find("meta", {"name": "twitter:title"})
        if twitter_title and twitter_title.get("content"):
            title = twitter_title["content"].strip()
            if title and len(title) > 2:
                self._log(f"通过 twitter:title 元标签提取到标题: {title[:30]}...")
                return title

        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True)
            if title and len(title) > 2:
                title = re.sub(r'\s+', ' ', title)
                if " - " in title:
                    parts = title.split(" - ")
                    if len(parts) > 1:
                        candidate = parts[0].strip()
                        if len(candidate) > 5:
                            self._log(f"通过 title 标签提取到标题（分割后）: {candidate[:30]}...")
                            return candidate
                elif " | " in title:
                    parts = title.split(" | ")
                    if len(parts) > 1:
                        candidate = parts[0].strip()
                        if len(candidate) > 5:
                            self._log(f"通过 title 标签提取到标题（分割后）: {candidate[:30]}...")
                            return candidate
                self._log(f"通过 title 标签提取到标题: {title[:30]}...")
                return title

        self._log("未能提取到文章标题")
        return None

    def _extract_content(self, soup: BeautifulSoup) -> Optional[str]:
        """
        提取文章正文

        Args:
            soup: BeautifulSoup对象

        Returns:
            文章正文内容，如果提取失败返回None
        """
        self._log("开始提取文章正文...")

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
            ".art-content",
            ".g-art",
            ".m-art",
            ".g-content",
            ".m-content",
            ".news_text",
            ".article_text",
            ".content_text",
            "[class*='content']",
            "[id*='content']",
            "[class*='article']",
            "[id*='article']",
            "[class*='detail']",
            "[id*='detail']",
            "[class*='text']",
            "[id*='text']",
        ]

        exclude_tags = [
            "script", "style", "iframe", "nav", "footer", "aside", "header",
            "noscript", "svg", "canvas", "audio", "video", "form", "select",
            "input", "button", "textarea", "label", "fieldset", "legend",
            "table", "thead", "tbody", "tfoot", "tr", "th", "td", "caption",
            "ul", "ol", "li", "dl", "dt", "dd", "menu", "menuitem",
            "figure", "figcaption", "picture", "source", "img", "area", "map",
            "blockquote", "q", "cite", "abbr", "acronym", "address",
            "del", "ins", "s", "strike", "u", "b", "i", "em", "strong",
            "small", "mark", "sub", "sup", "time", "data", "code", "var",
            "samp", "kbd", "pre", "listing", "plaintext", "xmp",
            "details", "summary", "dialog", "template", "slot",
        ]

        exclude_classes = [
            "nav", "footer", "aside", "header", "sidebar", "menu", "related",
            "recommend", "comment", "comments", "share", "like", "favorite",
            "collect", "follow", "subscribe", "advert", "ad", "ads", "banner",
            "popup", "modal", "dialog", "tooltip", "hint", "help", "guide",
            "breadcrumb", "pager", "pagination", "page-nav", "page_nav",
            "next-page", "prev-page", "next_page", "prev_page",
            "author", "editor", "writer", "reporter", "source", "from",
            "copyright", "disclaimer", "terms", "privacy", "policy",
            "login", "register", "signup", "signin", "logout", "signout",
            "search", "filter", "sort", "order", "category", "tag", "topic",
            "sidebar", "widget", "module", "block", "box", "card",
            "hot", "new", "latest", "featured", "recommended", "popular",
            "trending", "top", "rank", "list", "gallery", "slide", "carousel",
            "video-player", "audio-player", "media-player",
            "social", "share-btn", "share-button", "social-share",
            "weibo", "wechat", "qq", "twitter", "facebook", "linkedin",
            "print", "email", "feedback", "report", "complain",
        ]

        exclude_ids = [
            "nav", "footer", "aside", "header", "sidebar", "menu", "related",
            "recommend", "comment", "comments", "share", "like", "favorite",
            "collect", "follow", "subscribe", "advert", "ad", "ads", "banner",
            "popup", "modal", "dialog", "tooltip", "hint", "help", "guide",
            "breadcrumb", "pager", "pagination", "page-nav", "page_nav",
            "login", "register", "signup", "signin", "logout", "signout",
            "search", "filter", "sort", "order", "category", "tag", "topic",
            "sidebar", "widget", "module", "block", "box", "card",
        ]

        for selector in content_selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    self._log(f"尝试使用选择器 '{selector}' 提取内容...")

                    for tag_name in exclude_tags:
                        for tag in element.find_all(tag_name):
                            tag.decompose()

                    for exclude_class in exclude_classes:
                        for tag in element.find_all(class_=re.compile(exclude_class, re.IGNORECASE)):
                            tag.decompose()

                    for exclude_id in exclude_ids:
                        for tag in element.find_all(id=re.compile(exclude_id, re.IGNORECASE)):
                            tag.decompose()

                    paragraphs = []
                    for p in element.find_all("p"):
                        text = p.get_text(strip=True)
                        if text and len(text) > 5:
                            paragraphs.append(text)

                    if not paragraphs:
                        for div in element.find_all("div"):
                            text = div.get_text(strip=True)
                            if text and len(text) > 20:
                                if not div.find("p"):
                                    paragraphs.append(text)

                    if not paragraphs:
                        text = element.get_text(strip=True)
                        if text and len(text) > 50:
                            paragraphs = [text]

                    if paragraphs:
                        content = "\n".join(paragraphs)
                        self._log(f"通过选择器 '{selector}' 提取到 {len(paragraphs)} 段内容，共 {len(content)} 字符")
                        return content
            except Exception as e:
                self._log(f"选择器 '{selector}' 执行出错: {e}")
                continue

        self._log("尝试从所有 <p> 标签中提取内容...")
        all_paragraphs = []
        for p in soup.find_all("p"):
            parent_classes = []
            parent_ids = []
            parent = p.parent
            depth = 0
            while parent and depth < 10:
                if parent.get("class"):
                    parent_classes.extend([str(c).lower() for c in parent.get("class")])
                if parent.get("id"):
                    parent_ids.append(str(parent.get("id")).lower())
                parent = parent.parent
                depth += 1

            should_skip = False
            for exclude_class in exclude_classes:
                exclude_lower = exclude_class.lower()
                if any(exclude_lower in pc for pc in parent_classes):
                    should_skip = True
                    break
                if any(exclude_lower in pid for pid in parent_ids):
                    should_skip = True
                    break

            if should_skip:
                continue

            text = p.get_text(strip=True)
            if text and len(text) > 20:
                all_paragraphs.append(text)

        if all_paragraphs:
            self._log(f"从 <p> 标签中提取到 {len(all_paragraphs)} 段内容")
            return "\n".join(all_paragraphs[:50])

        self._log("尝试从所有文本内容中提取...")
        body = soup.find("body")
        if body:
            for tag_name in exclude_tags:
                for tag in body.find_all(tag_name):
                    tag.decompose()

            text = body.get_text(separator="\n", strip=True)
            lines = [line.strip() for line in text.split("\n") if line.strip()]
            long_lines = [line for line in lines if len(line) > 30]

            if long_lines:
                self._log(f"从 body 文本中提取到 {len(long_lines)} 行长内容")
                return "\n".join(long_lines[:50])

        self._log("未能提取到文章正文内容")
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
        self._log("开始提取发布时间...")

        time_patterns = [
            r"\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}:\d{1,2}",
            r"\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}时\d{1,2}分",
            r"\d{4}-\d{2}-\d{2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}/\d{2}/\d{2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}\.\d{1,2}\.\d{1,2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}年\d{1,2}月\d{1,2}日",
            r"\d{4}-\d{2}-\d{2}",
            r"\d{4}/\d{2}/\d{2}",
            r"\d{4}\.\d{1,2}\.\d{1,2}",
            r"\d{2}月\d{1,2}日\s*\d{1,2}:\d{1,2}",
            r"\d{2}月\d{1,2}日",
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
            ".pub-time",
            ".pub-date",
            ".publish-date",
            ".article-date",
            ".news-date",
            ".post-date",
            ".date",
            "#date",
            "#time",
            "[class*='time']",
            "[class*='date']",
            "[id*='time']",
            "[id*='date']",
            "[class*='Time']",
            "[class*='Date']",
            "[id*='Time']",
            "[id*='Date']",
        ]

        time_attributes = [
            "datetime",
            "pubdate",
            "publish-date",
            "published-time",
            "created-time",
            "updated-time",
            "time",
            "date",
        ]

        self._log("尝试从URL中提取日期...")
        url_time = self._extract_time_from_url(url)
        if url_time:
            self._log(f"从URL中提取到时间: {url_time}")
            return url_time

        self._log("尝试从元标签中提取时间...")
        meta_time_patterns = [
            ("meta", {"property": "article:published_time"}),
            ("meta", {"property": "og:time"}),
            ("meta", {"name": "pubdate"}),
            ("meta", {"name": "publishdate"}),
            ("meta", {"name": "date"}),
            ("meta", {"name": "time"}),
            ("meta", {"itemprop": "datePublished"}),
            ("meta", {"itemprop": "dateModified"}),
            ("time", {}),
        ]

        for tag_name, attrs in meta_time_patterns:
            try:
                elements = soup.find_all(tag_name, attrs)
                for element in elements:
                    if element.get("content"):
                        time_str = element["content"]
                        for pattern in time_patterns:
                            match = re.search(pattern, time_str)
                            if match:
                                normalized = self._normalize_time(match.group())
                                self._log(f"从元标签提取到时间: {normalized}")
                                return normalized
                        if re.search(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', time_str):
                            match = re.search(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', time_str)
                            if match:
                                normalized = match.group().replace('T', ' ')
                                self._log(f"从元标签提取到ISO时间: {normalized}")
                                return normalized
                        if re.search(r'\d{4}-\d{2}-\d{2}', time_str):
                            match = re.search(r'\d{4}-\d{2}-\d{2}', time_str)
                            if match:
                                normalized = match.group() + " 00:00"
                                self._log(f"从元标签提取到日期: {normalized}")
                                return normalized

                    for attr in time_attributes:
                        if element.get(attr):
                            time_str = element[attr]
                            for pattern in time_patterns:
                                match = re.search(pattern, time_str)
                                if match:
                                    normalized = self._normalize_time(match.group())
                                    self._log(f"从属性 {attr} 提取到时间: {normalized}")
                                    return normalized
            except Exception as e:
                self._log(f"查找元标签时出错: {e}")
                continue

        self._log("尝试从页面文本中提取时间...")
        page_text = soup.get_text()

        for pattern in time_patterns:
            try:
                matches = list(re.finditer(pattern, page_text))
                for match in matches:
                    time_str = match.group()
                    normalized = self._normalize_time(time_str)
                    if normalized and len(normalized) >= 10:
                        self._log(f"从页面文本提取到时间: {normalized}")
                        return normalized
            except Exception as e:
                self._log(f"正则匹配时出错: {e}")
                continue

        self._log("尝试从时间选择器中提取时间...")
        for selector in time_selectors:
            try:
                elements = soup.select(selector)
                for element in elements:
                    text = element.get_text(strip=True)
                    if text:
                        for pattern in time_patterns:
                            match = re.search(pattern, text)
                            if match:
                                normalized = self._normalize_time(match.group())
                                self._log(f"从选择器 '{selector}' 提取到时间: {normalized}")
                                return normalized

                    for attr in time_attributes:
                        if element.get(attr):
                            time_str = element[attr]
                            for pattern in time_patterns:
                                match = re.search(pattern, time_str)
                                if match:
                                    normalized = self._normalize_time(match.group())
                                    self._log(f"从选择器 '{selector}' 的属性 {attr} 提取到时间: {normalized}")
                                    return normalized
            except Exception as e:
                self._log(f"选择器 '{selector}' 执行出错: {e}")
                continue

        self._log("未能提取到发布时间")
        return None

    def _extract_time_from_url(self, url: str) -> Optional[str]:
        """
        从URL中提取日期时间

        Args:
            url: 文章URL

        Returns:
            提取到的时间字符串，如果失败返回None
        """
        url_patterns = [
            (r'(\d{4})-(\d{2})-(\d{2})', r'\1-\2-\3'),
            (r'(\d{4})/(\d{2})/(\d{2})', r'\1-\2-\3'),
            (r'(\d{4})\.(\d{2})\.(\d{2})', r'\1-\2-\3'),
            (r'(\d{4})(\d{2})(\d{2})', r'\1-\2-\3'),
            (r'(\d{4})/(\d{2})/(\d{1,2})', r'\1-\2-\3'),
        ]

        for pattern, replacement in url_patterns:
            match = re.search(pattern, url)
            if match:
                try:
                    date_str = re.sub(pattern, replacement, match.group())
                    return date_str + " 00:00"
                except Exception:
                    continue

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
        self._log(f"开始爬取网站: {website_url}")
        self._log(f"配置: max_articles={max_articles}, filter_today={filter_today}")

        print("="*60)
        print(f"  开始爬取网站: {website_url}")
        print("="*60)

        print("\n[步骤 1/3] 从网站获取文章链接...")
        all_links = self.extract_links_from_website(website_url)
        print(f"共获取到 {len(all_links)} 个链接")
        self._log(f"获取到 {len(all_links)} 个链接")

        if not all_links:
            print("\n警告: 未获取到任何文章链接")
            print("可能的原因：")
            print("1. 网站结构与预期不符")
            print("2. 网站有反爬虫机制")
            print("3. 网络连接问题")
            self._log("未获取到任何文章链接")
            return []

        print(f"\n[步骤 2/3] 开始抓取文章内容...")
        articles = []
        all_fetched_articles = []
        processed = 0
        today_count = 0
        non_today_count = 0

        for url in all_links:
            if len(articles) >= max_articles:
                self._log(f"已达到最大文章数 {max_articles}，停止抓取")
                break

            processed += 1
            if processed % 5 == 0:
                print(f"已处理 {processed}/{len(all_links)} 个链接...")

            self._log(f"处理链接 {processed}/{len(all_links)}: {url}")
            article = self.fetch_article(url)

            if article:
                all_fetched_articles.append(article)
                is_today = article.get("is_today", False)

                if is_today:
                    today_count += 1
                else:
                    non_today_count += 1

                self._log(f"文章标题: {article.get('title', '无标题')[:30]}...")
                self._log(f"文章是否为今日: {is_today}")
                self._log(f"文章发布时间: {article.get('publish_time', '未知')}")

                if filter_today:
                    if is_today:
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
            else:
                self._log(f"未能获取文章内容: {url}")

        self._log(f"抓取统计: 今日文章={today_count}, 非今日文章={non_today_count}")

        if filter_today and len(articles) < max_articles and len(all_fetched_articles) > 0:
            self._log(f"今日文章数量不足 ({len(articles)}/{max_articles})，考虑使用非今日文章补充...")
            print(f"\n提示: 今日文章数量不足（仅找到 {len(articles)} 篇），正在尝试补充其他文章...")

            additional_needed = max_articles - len(articles)
            additional_added = 0

            for article in all_fetched_articles:
                if additional_added >= additional_needed:
                    break
                if not article.get("is_today", False) and article not in articles:
                    articles.append(article)
                    additional_added += 1
                    title = article['title'][:30]
                    if len(article['title']) > 30:
                        title += "..."
                    print(f"  [补充文章] {title}")
                    self._log(f"补充文章: {title}")

            if additional_added > 0:
                print(f"已补充 {additional_added} 篇非今日文章")

        print(f"\n{'='*60}")
        print(f"  抓取完成: 共找到 {len(articles)} 篇文章")
        if filter_today:
            print(f"  （其中今日文章: {today_count} 篇，补充文章: {len(articles) - today_count if len(articles) > today_count else 0} 篇）")
        print(f"{'='*60}")

        self._log(f"最终返回 {len(articles)} 篇文章")
        return articles
