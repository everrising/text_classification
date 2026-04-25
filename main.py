import os
import sys
from datetime import datetime

from config import DEFAULT_CATEGORIES
from crawler import XinhuaCrawler
from data_cleaner import DataCleaner
from html_outputter import HTMLOutputter
from text_classifier import TextClassifier


class OutputFormatter:
    """输出格式化器"""

    @staticmethod
    def format_article(article, index):
        """格式化单篇文章输出"""
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"【第 {index} 篇】")
        lines.append(f"{'='*60}")

        title = article.get("title", "无标题")
        lines.append(f"标题: {title}")

        url = article.get("url", "无链接")
        lines.append(f"链接: {url}")

        publish_time = article.get("publish_time", "未知")
        lines.append(f"发布时间: {publish_time}")

        category = article.get("category", "未分类")
        confidence = article.get("confidence", 0.0)
        lines.append(f"\n【分类结果】")
        lines.append(f"分类: {category}")
        lines.append(f"置信度: {confidence:.2%}")

        reason = article.get("category_reason", "")
        if reason:
            lines.append(f"分类理由: {reason}")

        lines.append(f"\n【内容预览】")
        content = article.get("cleaned_content", "")
        if content:
            preview = content[:200]
            if len(content) > 200:
                preview += "..."
            lines.append(preview)
        else:
            lines.append("(无内容预览)")

        lines.append('='*60)

        return "\n".join(lines)

    @staticmethod
    def format_summary(articles):
        """格式化汇总输出"""
        lines = []
        lines.append(f"\n{'#'*60}")
        lines.append(f"# 新华网今日文章分类汇总")
        lines.append(f"# 统计时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"# 共处理 {len(articles)} 篇文章")
        lines.append(f"{'#'*60}")

        category_stats = {}
        for article in articles:
            category = article.get("category", "未分类")
            if category not in category_stats:
                category_stats[category] = 0
            category_stats[category] += 1

        lines.append(f"\n【分类统计】")
        for category, count in sorted(category_stats.items(), key=lambda x: -x[1]):
            percentage = (count / len(articles)) * 100 if articles else 0
            lines.append(f"  {category}: {count} 篇 ({percentage:.1f}%)")

        lines.append(f"\n{'#'*60}")
        lines.append(f"# 文章列表（按分类）")
        lines.append(f"{'#'*60}")

        articles_by_category = {}
        for article in articles:
            category = article.get("category", "未分类")
            if category not in articles_by_category:
                articles_by_category[category] = []
            articles_by_category[category].append(article)

        for category in sorted(articles_by_category.keys()):
            lines.append(f"\n--- {category} ---")
            for i, article in enumerate(articles_by_category[category], 1):
                title = article.get("title", "无标题")
                url = article.get("url", "无链接")
                lines.append(f"  {i}. {title}")
                lines.append(f"     链接: {url}")

        return "\n".join(lines)


def main():
    """主函数"""
    print("="*60)
    print("  新华网今日内容爬虫与分类系统")
    print(f"  当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    print("\n[步骤 1/5] 初始化模块...")
    try:
        crawler = XinhuaCrawler()
        cleaner = DataCleaner()
        classifier = TextClassifier()
    except ValueError as e:
        print(f"错误: {e}")
        print("\n请按以下步骤配置 API:")
        print("1. 复制 .env.example 文件为 .env")
        print("2. 在 .env 文件中填写你的 API_KEY")
        print("3. 详细配置说明请参考 README.md")
        sys.exit(1)

    print(f"\n[步骤 2/5] 抓取新华网今日文章...")
    articles = crawler.crawl_today_articles(max_articles=15)

    if not articles:
        print("\n警告: 未抓取到今日文章，请检查网络连接或稍后重试。")
        print("系统将使用示例数据进行测试...")
        articles = get_sample_articles()

    print(f"\n[步骤 3/5] 清洗数据...")
    cleaned_articles = cleaner.clean_articles(articles)
    print(f"成功清洗 {len(cleaned_articles)} 篇文章")

    print(f"\n[步骤 4/5] 文本分类...")
    print(f"可用分类: {', '.join(DEFAULT_CATEGORIES)}")
    classified_articles = classifier.classify_batch(cleaned_articles, delay=0.5)

    print(f"\n[步骤 5/5] 输出结果...")

    print("\n" + "="*60)
    print("  详细文章信息")
    print("="*60)

    for i, article in enumerate(classified_articles, 1):
        print(OutputFormatter.format_article(article, i))

    print("\n" + "="*60)
    print("  分类汇总")
    print("="*60)
    print(OutputFormatter.format_summary(classified_articles))

    print("\n" + "="*60)
    print("  生成可视化HTML报告...")
    print("="*60)

    html_output_path = os.path.join(os.path.dirname(__file__), "news_report.html")
    HTMLOutputter.generate_html(classified_articles, html_output_path)
    print(f"HTML报告已生成: {html_output_path}")

    print("\n正在浏览器中打开报告...")
    file_url = HTMLOutputter.open_in_browser(html_output_path)
    print(f"报告地址: {file_url}")

    print("\n" + "="*60)
    print("  执行完成!")
    print("="*60)

    return classified_articles


def get_sample_articles():
    """获取示例文章（用于测试）"""
    return [
        {
            "url": "https://example.com/test1",
            "title": "国务院发布2024年经济发展新政策",
            "content": "国务院今日召开新闻发布会，发布2024年经济发展新政策。政策重点围绕高质量发展、科技创新、民生改善等方面展开。国家发改委表示，将继续实施积极的财政政策和稳健的货币政策，保持经济运行在合理区间。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
        },
        {
            "url": "https://example.com/test2",
            "title": "人工智能技术取得重大突破",
            "content": "中国科学院今日宣布，在人工智能领域取得重大突破。研究团队开发的新一代大语言模型在多项国际基准测试中取得优异成绩。该模型在自然语言理解、知识推理等方面表现出色，将广泛应用于教育、医疗、金融等领域。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
        },
        {
            "url": "https://example.com/test3",
            "title": "中国女排在世界联赛中夺冠",
            "content": "中国女排在今日进行的世界女排联赛总决赛中，以3:1战胜对手，成功夺得冠军。这是中国女排时隔三年再次获得该项赛事的冠军。教练表示，这场胜利是全队共同努力的结果，感谢全国球迷的支持。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
        },
    ]


if __name__ == "__main__":
    main()
