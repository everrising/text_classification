import re


class DataCleaner:
    """数据清洗类"""

    def __init__(self, max_length=4000):
        self.max_length = max_length

    def clean_article(self, article):
        """清洗单篇文章"""
        if not article:
            return None

        cleaned_title = self._clean_text(article.get("title", ""))
        cleaned_content = self._clean_text(article.get("content", ""))

        combined_text = self._combine_title_content(cleaned_title, cleaned_content)

        cleaned_article = article.copy()
        cleaned_article.update({
            "cleaned_title": cleaned_title,
            "cleaned_content": cleaned_content,
            "combined_text": combined_text,
        })

        return cleaned_article

    def _clean_text(self, text):
        """清洗文本"""
        if not text:
            return ""

        text = self._remove_html_tags(text)

        text = self._remove_special_characters(text)

        text = self._normalize_whitespace(text)

        text = self._remove_redundant_phrases(text)

        return text.strip()

    def _remove_html_tags(self, text):
        """移除HTML标签"""
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'&[a-zA-Z]+;', ' ', text)
        text = re.sub(r'&#\d+;', ' ', text)
        return text

    def _remove_special_characters(self, text):
        """移除特殊字符"""
        text = re.sub(r'[\r\n\t]+', '\n', text)

        text = re.sub(r'[◆●■▲▼▶◀★☆◇□△▽▷◁]', ' ', text)

        text = re.sub(r'[─━│┃┄┅┆┇┈┉┊┋┌┍┎┏┐┑┒┓└┕┖┗┘┙┚┛├┝┞┟┠┡┢┣┤┥┦┧┨┩┪┫┬┭┮┯┰┱┲┳┴┵┶┷┸┹┺┻┼┽┾┿╀╁╂╃╄╅╆╇╈╉╊╋]', ' ', text)

        text = re.sub(r'[═║╒╓╔╕╖╗╘╙╚╛╜╝╞╟╠╡╢╣╤╥╦╧╨╩╪╫╬]', ' ', text)

        text = re.sub(r'[╭╮╯╰╱╲╳╴╵╶╷╸╹╺╻╼╽╾╿]', ' ', text)

        text = re.sub(r'[\u2500-\u257F]+', ' ', text)

        text = re.sub(r'[─━│┃┄┅┆┇┈┉┊┋]', ' ', text)

        text = re.sub(r'[\x00-\x1F\x7F-\x9F]', ' ', text)

        text = re.sub(r'\s+', ' ', text)

        return text

    def _normalize_whitespace(self, text):
        """规范化空白字符"""
        lines = text.split('\n')
        cleaned_lines = []

        for line in lines:
            line = line.strip()
            if line:
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

    def _remove_redundant_phrases(self, text):
        """移除冗余短语"""
        redundant_phrases = [
            r'点击观看视频',
            r'点击查看更多',
            r'扫码关注',
            r'更多精彩内容',
            r'请点击',
            r'相关推荐',
            r'猜你喜欢',
            r'上一页',
            r'下一页',
            r'第\d+页',
            r'共\d+页',
            r'来源[：:]\s*\S+',
            r'作者[：:]\s*\S+',
            r'编辑[：:]\s*\S+',
            r'责任编辑[：:]\s*\S+',
            r'校对[：:]\s*\S+',
            r'审核[：:]\s*\S+',
            r'监制[：:]\s*\S+',
            r'策划[：:]\s*\S+',
            r'统筹[：:]\s*\S+',
            r'新华网.*?版权所有',
            r'Copyright.*?Xinhua',
            r'All Rights Reserved',
        ]

        for pattern in redundant_phrases:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)

        return text

    def _combine_title_content(self, title, content):
        """组合标题和内容"""
        if not title and not content:
            return ""

        if title and not content:
            combined = title
        elif not title and content:
            combined = content
        else:
            combined = f"标题：{title}\n\n内容：{content}"

        if len(combined) > self.max_length:
            combined = combined[:self.max_length] + "...（内容已截断）"

        return combined

    def clean_articles(self, articles):
        """批量清洗文章"""
        cleaned_articles = []
        for article in articles:
            cleaned = self.clean_article(article)
            if cleaned and cleaned.get("combined_text"):
                cleaned_articles.append(cleaned)
        return cleaned_articles
