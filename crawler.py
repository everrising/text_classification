import re
from datetime import datetime
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from config import XINHUA_BASE_URL


class XinhuaCrawler:
    """新华网爬虫类"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })
        self.today = datetime.now().strftime("%Y-%m-%d")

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
        home_url = XINHUA_BASE_URL
        html = self.get_page(home_url)
        if not html:
            return []

        soup = BeautifulSoup(html, "lxml")
        links = set()

        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            full_url = urljoin(XINHUA_BASE_URL, href)

            if self._is_valid_article_url(full_url):
                links.add(full_url)

        return list(links)

    def extract_links_from_channels(self, max_channels=5):
        """从新华网各频道提取文章链接"""
        channels = [
            "politics",  # 政治
            "economy",   # 经济
            "tech",      # 科技
            "culture",   # 文化
            "edu",       # 教育
            "sports",    # 体育
            "ent",       # 娱乐
            "society",   # 社会
            "world",     # 国际
            "mil",       # 军事
        ]

        all_links = set()

        for channel in channels[:max_channels]:
            channel_url = f"{XINHUA_BASE_URL}/{channel}/"
            html = self.get_page(channel_url)
            if not html:
                continue

            soup = BeautifulSoup(html, "lxml")
            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"]
                full_url = urljoin(XINHUA_BASE_URL, href)

                if self._is_valid_article_url(full_url):
                    all_links.add(full_url)

        return list(all_links)

    def _is_valid_article_url(self, url):
        """判断是否为有效的文章URL"""
        if not url.startswith("http"):
            return False

        if "xinhuanet.com" not in url:
            return False

        exclude_patterns = [
            r"/photo/",
            r"/video/",
            r"/slide/",
            r"/live/",
            r"/special/",
            r"#",
            r"\.pdf$",
            r"\.doc$",
            r"\.xls$",
            r"\.zip$",
        ]

        for pattern in exclude_patterns:
            if re.search(pattern, url):
                return False

        if re.search(r"/\d{4}-\d{2}-\d{2}/", url):
            return True

        if re.search(r"/\d{4}-\d{2}/\d{1,2}/", url):
            return True

        if re.search(r"/c_\d+_\d+\.html?$", url):
            return True

        if re.search(r"/content_\d+\.html?$", url):
            return True

        if re.search(r"/c_\d+\.html?$", url):
            return True

        if re.search(r"/\d+-\d+/\d+/content_\d+\.htm$", url):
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
        publish_time = self._extract_publish_time(soup)

        if not title or not content:
            return None

        is_today = self._is_today_article(publish_time)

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
            "h1",
            ".title h1",
        ]

        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                if title and len(title) > 2:
                    return title

        return None

    def _extract_content(self, soup):
        """提取文章正文"""
        content_selectors = [
            "#p-detail",
            ".article-content",
            ".content",
            "#content",
            ".detail-content",
            "#detail",
        ]

        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                paragraphs = []
                for p in element.find_all("p"):
                    text = p.get_text(strip=True)
                    if text and len(text) > 5:
                        paragraphs.append(text)

                if paragraphs:
                    return "\n".join(paragraphs)

        all_paragraphs = []
        for p in soup.find_all("p"):
            text = p.get_text(strip=True)
            if text and len(text) > 20:
                all_paragraphs.append(text)

        if all_paragraphs:
            return "\n".join(all_paragraphs[:50])

        return None

    def _extract_publish_time(self, soup):
        """提取发布时间"""
        time_patterns = [
            r"\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}:\d{1,2}",
            r"\d{4}-\d{2}-\d{2}\s*\d{1,2}:\d{1,2}",
            r"\d{4}/\d{2}/\d{2}\s*\d{1,2}:\d{1,2}",
        ]

        time_selectors = [
            ".time",
            ".publish-time",
            "#publish-time",
            ".article-time",
            ".source-time",
        ]

        page_text = soup.get_text()

        for pattern in time_patterns:
            match = re.search(pattern, page_text)
            if match:
                return self._normalize_time(match.group())

        for selector in time_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                for pattern in time_patterns:
                    match = re.search(pattern, text)
                    if match:
                        return self._normalize_time(match.group())

        return None

    def _normalize_time(self, time_str):
        """标准化时间格式"""
        time_str = time_str.replace("年", "-").replace("月", "-").replace("日", " ")
        time_str = time_str.replace("/", "-")
        return time_str.strip()

    def _is_today_article(self, publish_time):
        """判断是否为今日文章"""
        if not publish_time:
            return False

        today = datetime.now().strftime("%Y-%m-%d")

        if today in publish_time:
            return True

        try:
            article_date = datetime.strptime(publish_time[:10], "%Y-%m-%d")
            return article_date.date() == datetime.now().date()
        except ValueError:
            return False

    def crawl_today_articles(self, max_articles=20):
        """抓取今日文章"""
        print("正在从新华网首页获取文章链接...")
        home_links = self.extract_links_from_home()
        print(f"从首页获取到 {len(home_links)} 个链接")

        print("正在从新华网各频道获取文章链接...")
        channel_links = self.extract_links_from_channels()
        print(f"从频道获取到 {len(channel_links)} 个链接")

        all_links = set(home_links + channel_links)
        print(f"共获取到 {len(all_links)} 个唯一链接")

        today_articles = []
        processed = 0

        for url in all_links:
            if len(today_articles) >= max_articles:
                break

            processed += 1
            if processed % 5 == 0:
                print(f"已处理 {processed}/{len(all_links)} 个链接")

            article = self.fetch_article(url)
            if article and article.get("is_today"):
                today_articles.append(article)
                print(f"找到今日文章: {article['title'][:30]}...")

        print(f"\n共找到 {len(today_articles)} 篇今日文章")
        return today_articles
