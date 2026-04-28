import os
import sys
import time
from datetime import datetime
from typing import List, Dict, Optional, Callable

from config import DEFAULT_CATEGORIES
from crawler import XinhuaCrawler
from data_cleaner import DataCleaner
from html_outputter import HTMLOutputter
from text_classifier import TextClassifier
from gui import CrawlerGUI
from website_analyzer import WebsiteAnalyzer
from universal_crawler import UniversalCrawler
from deep_explorer import DeepExplorer
from similarity_analyzer import SimilarityAnalyzer
from correlation_cloud import CorrelationCloudGenerator
from cloud_analyzer import CloudAnalyzer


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
    def format_summary(articles, website_name="未知网站"):
        """格式化汇总输出"""
        lines = []
        lines.append(f"\n{'#'*60}")
        lines.append(f"# {website_name}今日文章分类汇总")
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


def run_crawler_for_website(website_info: Dict, gui: CrawlerGUI = None) -> List[Dict]:
    """
    为指定网站运行爬虫和分类流程

    Args:
        website_info: 网站信息字典，包含url, website_name等
        gui: GUI界面引用（可选），用于在界面上显示消息

    Returns:
        分类后的文章列表
    """
    def log_message(message):
        if gui:
            gui.show_message(message)
        print(message)

    website_name = website_info.get("website_name", "未知网站")
    website_url = website_info.get("url", "")
    confidence = website_info.get("confidence", 0.0)
    reason = website_info.get("reason", "")

    log_message("="*60)
    log_message(f"  网站分析结果")
    log_message("="*60)
    log_message(f"网站名称: {website_name}")
    log_message(f"网站URL: {website_url}")
    log_message(f"分析置信度: {confidence:.2%}")
    log_message(f"分析理由: {reason}")
    log_message("="*60)

    log_message("\n[步骤 1/5] 初始化模块...")
    try:
        cleaner = DataCleaner()
        classifier = TextClassifier(
            max_retries=3,
            retry_delay=2.0,
            timeout=90
        )
    except ValueError as e:
        log_message(f"错误: {e}")
        log_message("\n请按以下步骤配置 API:")
        log_message("1. 复制 .env.example 文件为 .env")
        log_message("2. 在 .env 文件中填写你的 API_KEY")
        log_message("3. 详细配置说明请参考 README.md")
        return []

    log_message(f"\n[步骤 2/5] 抓取网站文章...")
    log_message(f"目标网站: {website_name} ({website_url})")
    log_message(f"提示: 为确保分类失败时有足够的备用文章，将抓取更多文章...")

    TARGET_ARTICLES = 15
    SPARE_RATIO = 2.0
    articles_to_crawl = int(TARGET_ARTICLES * SPARE_RATIO)

    crawler = UniversalCrawler(base_url=website_url)
    all_articles = crawler.crawl_articles(website_url, max_articles=articles_to_crawl, filter_today=True)

    if not all_articles:
        log_message("\n警告: 未抓取到今日文章，请检查网络连接或稍后重试。")
        log_message("系统将使用示例数据进行测试...")
        all_articles = get_sample_articles()

    log_message(f"\n[步骤 3/5] 清洗数据...")
    cleaned_articles = cleaner.clean_articles(all_articles)
    log_message(f"成功清洗 {len(cleaned_articles)} 篇文章")

    log_message(f"\n[步骤 4/5] 文本分类...")
    log_message(f"可用分类: {', '.join(DEFAULT_CATEGORIES)}")
    log_message(f"目标: 成功分类 {TARGET_ARTICLES} 篇文章")
    log_message(f"策略: 如果分类失败，将自动从备用文章中替换...")

    classified_articles = classify_with_replacement(
        classifier,
        cleaned_articles,
        target_count=TARGET_ARTICLES,
        delay=0.1,
        log_func=log_message
    )

    log_message(f"\n[步骤 5/8] 生成战略分析报告...")
    news_summary = classifier.summarize(
        classified_articles,
        website_name=website_name
    )
    
    if news_summary:
        log_message("\n" + "="*60)
        log_message("  📋 新闻简报")
        log_message("="*60)
        log_message(news_summary)
    else:
        log_message("  新闻简报生成失败（API调用失败或未配置API密钥）")

    correlation_cloud_data = None
    cloud_analysis = None
    
    log_message(f"\n[步骤 6/8] 生成相关性云图...")
    
    try:
        cloud_generator = CorrelationCloudGenerator()
        
        log_message("  正在收集深度探索的相关文章...")
        explorer = DeepExplorer()
        related_articles = []
        
        if len(classified_articles) >= 1:
            main_article = classified_articles[0]
            related_articles = explorer.search_related_articles(
                article_url=main_article.get("url", ""),
                article_title=main_article.get("title", ""),
                max_articles=10,
                days_back=5
            )
            log_message(f"  从深度探索找到 {len(related_articles)} 篇相关文章")
        
        log_message("  正在计算文章相似度...")
        cloud_data = cloud_generator.generate_cloud(
            articles=classified_articles,
            related_articles=related_articles
        )
        
        if cloud_data:
            correlation_cloud_data = cloud_data.to_dict()
            log_message(f"  云图生成完成: {len(cloud_data.nodes)} 个节点, {len(cloud_data.edges)} 条边")
        else:
            log_message("  云图生成失败或文章数量不足")
        
        if correlation_cloud_data:
            log_message(f"\n[步骤 7/8] 生成云图深度分析...")
            
            try:
                cloud_analyzer = CloudAnalyzer()
                analysis_result = cloud_analyzer.analyze_cloud(cloud_data)
                
                if analysis_result:
                    cloud_analysis = {
                        "full_analysis": analysis_result.full_analysis,
                        "summary": analysis_result.summary,
                        "key_insights": analysis_result.key_insights,
                        "domain_analysis": analysis_result.domain_analysis
                    }
                    log_message("  云图分析完成")
                    
                    log_message("\n" + "="*60)
                    log_message("  📊 云图分析摘要")
                    log_message("="*60)
                    log_message(analysis_result.summary)
                    
                    if analysis_result.key_insights:
                        log_message("\n【关键洞察】")
                        for insight in analysis_result.key_insights[:3]:
                            log_message(f"  • {insight}")
                else:
                    log_message("  云图分析失败")
            except Exception as e:
                log_message(f"  云图分析出错: {e}")
        else:
            log_message(f"\n[步骤 7/8] 跳过云图分析（无云图数据）")
    
    except Exception as e:
        log_message(f"  云图生成出错: {e}")
        import traceback
        log_message(traceback.format_exc())

    log_message(f"\n[步骤 8/8] 输出结果...")

    log_message("\n" + "="*60)
    log_message("  详细文章信息")
    log_message("="*60)

    for i, article in enumerate(classified_articles, 1):
        log_message(OutputFormatter.format_article(article, i))

    log_message("\n" + "="*60)
    log_message("  分类汇总")
    log_message("="*60)
    log_message(OutputFormatter.format_summary(classified_articles, website_name))

    log_message("\n" + "="*60)
    log_message("  生成可视化HTML报告...")
    log_message("="*60)

    html_output_path = os.path.join(os.path.dirname(__file__), "news_report.html")
    website_description = website_info.get("description", "自动抓取与智能分类")
    HTMLOutputter.generate_html(
        classified_articles, 
        html_output_path,
        website_name=website_name,
        website_url=website_url,
        website_description=website_description,
        news_summary=news_summary,
        correlation_cloud_data=correlation_cloud_data,
        cloud_analysis=cloud_analysis
    )
    log_message(f"HTML报告已生成: {html_output_path}")

    log_message("\n正在浏览器中打开报告...")
    file_url = HTMLOutputter.open_in_browser(html_output_path)
    log_message(f"报告地址: {file_url}")

    log_message("\n" + "="*60)
    log_message("  执行完成!")
    log_message("="*60)

    return classified_articles


def classify_with_replacement(
    classifier: TextClassifier,
    articles: List[Dict],
    target_count: int = 15,
    delay: float = 0.5,
    log_func: Callable = None
) -> List[Dict]:
    """
    智能分类文章，支持分类失败时自动替换

    Args:
        classifier: 文本分类器实例
        articles: 文章列表（包含备用文章）
        target_count: 目标成功分类数量
        delay: 分类间隔时间
        log_func: 日志输出函数

    Returns:
        成功分类的文章列表
    """
    def log(message):
        if log_func:
            log_func(message)
        print(message)

    classified_articles = []
    failed_articles = []
    article_pool = articles.copy()
    processed_urls = set()

    total_available = len(article_pool)
    log(f"\n开始智能分类流程...")
    log(f"文章池大小: {total_available} 篇")
    log(f"目标成功分类: {target_count} 篇")

    attempt_count = 0
    max_attempts = min(total_available, target_count * 3)

    while len(classified_articles) < target_count and attempt_count < max_attempts and article_pool:
        article = article_pool.pop(0)
        url = article.get("url", "")

        if url in processed_urls:
            continue

        processed_urls.add(url)
        attempt_count += 1

        current_target = len(classified_articles) + 1
        log(f"\n[尝试 {attempt_count}/{max_attempts}] 分类第 {current_target} 篇文章...")
        log(f"  标题: {article.get('title', '无标题')[:40]}...")

        text = article.get("combined_text", "")
        classification = classifier.classify(text)

        if classification:
            article_with_category = article.copy()
            article_with_category.update({
                "category": classification.get("category"),
                "confidence": classification.get("confidence"),
                "category_reason": classification.get("reason"),
            })
            classified_articles.append(article_with_category)
            log(f"  [成功] 分类为: {classification.get('category')} (置信度: {classification.get('confidence'):.2%})")
        else:
            failed_articles.append(article)
            log(f"  [失败] 分类失败，将从备用文章中替换...")

        if len(classified_articles) < target_count and article_pool:
            time.sleep(delay)

    log(f"\n{'='*60}")
    log(f"  智能分类结果统计")
    log(f"{'='*60}")
    log(f"总尝试次数: {attempt_count}")
    log(f"成功分类: {len(classified_articles)} 篇")
    log(f"分类失败: {len(failed_articles)} 篇")

    if len(classified_articles) < target_count:
        log(f"\n警告: 未能达到目标分类数量 ({len(classified_articles)}/{target_count})")
        log(f"可能的原因:")
        log(f"1. API服务不稳定或超时")
        log(f"2. 备用文章数量不足")
        log(f"3. 文章内容不适合分类")

        if failed_articles:
            log(f"\n将 {len(failed_articles)} 篇分类失败的文章标记为'未分类'...")
            for article in failed_articles:
                if len(classified_articles) >= target_count:
                    break
                article_with_category = article.copy()
                article_with_category.update({
                    "category": "未分类",
                    "confidence": 0.0,
                    "category_reason": "分类失败",
                })
                classified_articles.append(article_with_category)

    return classified_articles


def analyze_and_crawl(user_input: str, gui: CrawlerGUI = None) -> Optional[List[Dict]]:
    """
    分析用户输入并执行爬取

    Args:
        user_input: 用户输入的网站名或网址
        gui: GUI界面引用（可选）

    Returns:
        分类后的文章列表，如果失败返回None
    """
    def log_message(message):
        if gui:
            gui.show_message(message)
        print(message)

    log_message(f"\n正在分析用户输入: {user_input}")
    log_message("="*60)

    analyzer = WebsiteAnalyzer()
    website_info = analyzer.analyze(user_input)

    if not website_info:
        log_message("错误: 无法分析用户输入，请检查输入是否正确")
        return None

    return run_crawler_for_website(website_info, gui)


def main():
    """主函数"""
    print("="*60)
    print("  互联网内容爬虫与分类系统")
    print(f"  当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    def on_start(user_input):
        """GUI开始按钮回调函数"""
        analyze_and_crawl(user_input, gui)

    gui = CrawlerGUI()
    gui.set_start_callback(on_start)

    print("\n启动图形界面...")
    print("请在界面中输入想要爬取的网站名或网址，然后点击'开始爬取'按钮。")
    print("\n示例输入：")
    print("  - 新华网")
    print("  - 人民网")
    print("  - https://www.baidu.com")
    print("  - 科技新闻网站")

    gui.run()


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
