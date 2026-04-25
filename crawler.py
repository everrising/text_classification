import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from config import XINHUA_BASE_URL


NEWS_CN_BASE_URL = "https://www.news.cn"


class XinhuaCrawler:
    """新华网爬虫类"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.xinhuanet.com/",
        })
        self.today_str = datetime.now().strftime("%Y-%m-%d")
        self.today_short = datetime.now().strftime("%Y%m%d")

    def get_page(self, url, timeout=15):
        """获取页面内容"""
        try:
            response = self.session.get(url, timeout=timeout)
            response.encoding = "utf-8"
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"获取页面失败: {url}, 错误: {e}")
            return None

    def extract_links_from_home(self):
        """从新华网首页提取文章链接"""
        links = set()

        home_urls = [
            XINHUA_BASE_URL,
            NEWS_CN_BASE_URL,
        ]

        for home_url in home_urls:
            print(f"正在从 {home_url} 获取链接...")
            html = self.get_page(home_url)
            if not html:
                continue

            soup = BeautifulSoup(html, "lxml")

            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"]
                full_url = self._normalize_url(href, home_url)

                if full_url and self._is_valid_article_url(full_url):
                    links.add(full_url)

        return list(links)

    def extract_links_from_channels(self, max_channels=8):
        """从新华网各频道提取文章链接"""
        channels = [
            ("政治", "https://www.news.cn/politics/index.html"),
            ("国际", "https://www.news.cn/world/index.html"),
            ("财经", "https://www.news.cn/fortune/index.htm"),
            ("科技", "https://www.news.cn/tech/index.html"),
            ("体育", "https://www.news.cn/sports/"),
            ("文化", "https://www.news.cn/culture/"),
            ("娱乐", "https://www.news.cn/ent/index.html"),
            ("军事", "https://www.news.cn/milpro/index.htm"),
            ("教育", "https://education.news.cn/index.htm"),
            ("数字经济", "https://www.news.cn/digital/index.html"),
        ]

        all_links = set()

        for name, channel_url in channels[:max_channels]:
            print(f"正在从频道[{name}]获取链接: {channel_url}")
            html = self.get_page(channel_url)
            if not html:
                continue

            soup = BeautifulSoup(html, "lxml")
            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"]
                full_url = self._normalize_url(href, channel_url)

                if full_url and self._is_valid_article_url(full_url):
                    all_links.add(full_url)

        return list(all_links)

    def _normalize_url(self, href, base_url):
        """标准化URL"""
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

        if re.match(r'^www\.(xinhuanet|news)\.cn', href):
            return "https://" + href

        if re.match(r'^[a-z]+\.news\.cn', href):
            return "https://" + href

        return urljoin(base_url, href)

    def _is_valid_article_url(self, url):
        """判断是否为有效的文章URL"""
        if not url.startswith("http"):
            return False

        if "xinhuanet.com" not in url and "news.cn" not in url:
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
            r"\.png$",
            r"\.gif$",
            r"\.css$",
            r"\.js$",
            r"\.xml$",
            r"\.txt$",
            r"/index\.(html?|htm)$",
            r"/index_\d+\.(html?|htm)$",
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

        return False

    def fetch_article(self, url):
        """抓取单篇文章"""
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

        return {
            "url": url,
            "title": title,
            "content": content,
            "publish_time": publish_time,
            "is_today": is_today,
        }

    def _extract_title(self, soup):
        """提取文章标题"""
        title_selectors = [
            "h1.title",
            "h1#title",
            "h1.article-title",
            ".h-title h1",
            ".headline h1",
            ".title h1",
            "h1",
            ".page-title",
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

        return None

    def _extract_content(self, soup):
        """提取文章正文"""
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
        ]

        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                for tag in element.find_all(["script", "style", "iframe", "nav", "footer", "aside"]):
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

            exclude_classes = ["nav", "footer", "aside", "header", "sidebar", "menu", "related", "recommend"]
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

    def _extract_publish_time(self, soup, url):
        """提取发布时间"""
        time_patterns = [
            r"\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}:\d{1,2}",
            r"\d{4}-\d{2}-\d{2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}/\d{2}/\d{2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}年\d{1,2}月\d{1,2}日",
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

    def _normalize_time(self, time_str):
        """标准化时间格式"""
        time_str = time_str.replace("年", "-").replace("月", "-").replace("日", " ")
        time_str = time_str.replace("/", "-")
        return time_str.strip()

    def _is_today_article(self, publish_time, url):
        """判断是否为今日文章"""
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

    def crawl_today_articles(self, max_articles=15):
        """抓取今日文章"""
        print("="*60)
        print("  开始抓取新华网今日文章...")
        print("="*60)

        print("\n[步骤 1/3] 从首页获取文章链接...")
        home_links = self.extract_links_from_home()
        print(f"从首页获取到 {len(home_links)} 个链接")

        print("\n[步骤 2/3] 从各频道获取文章链接...")
        channel_links = self.extract_links_from_channels()
        print(f"从频道获取到 {len(channel_links)} 个链接")

        all_links = set(home_links + channel_links)
        print(f"\n共获取到 {len(all_links)} 个唯一链接")

        if not all_links:
            print("\n警告: 未获取到任何文章链接")
            return []

        print("\n[步骤 3/3] 过滤今日文章...")
        today_articles = []
        processed = 0

        for url in all_links:
            if len(today_articles) >= max_articles:
                break

            processed += 1
            if processed % 5 == 0:
                print(f"已处理 {processed}/{len(all_links)} 个链接...")

            article = self.fetch_article(url)
            if article:
                if article.get("is_today"):
                    today_articles.append(article)
                    title = article['title'][:30]
                    if len(article['title']) > 30:
                        title += "..."
                    print(f"  [找到今日文章] {title}")
                else:
                    pass

        print(f"\n{'='*60}")
        print(f"  抓取完成: 共找到 {len(today_articles)} 篇今日文章")
        print(f"{'='*60}")

        return today_articles
