from datetime import datetime

from data_cleaner import DataCleaner
from html_outputter import HTMLOutputter


def get_sample_articles_with_categories():
    """获取带分类的示例文章（用于测试HTML输出）"""
    return [
        {
            "url": "https://example.com/test1",
            "title": "国务院发布2024年经济发展新政策",
            "content": "国务院今日召开新闻发布会，发布2024年经济发展新政策。政策重点围绕高质量发展、科技创新、民生改善等方面展开。国家发改委表示，将继续实施积极的财政政策和稳健的货币政策，保持经济运行在合理区间。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
            "category": "政治",
            "confidence": 0.92,
            "category_reason": "文章内容涉及政府政策发布",
            "cleaned_content": "国务院今日召开新闻发布会，发布2024年经济发展新政策。政策重点围绕高质量发展、科技创新、民生改善等方面展开。国家发改委表示，将继续实施积极的财政政策和稳健的货币政策，保持经济运行在合理区间。"
        },
        {
            "url": "https://example.com/test2",
            "title": "人工智能技术取得重大突破",
            "content": "中国科学院今日宣布，在人工智能领域取得重大突破。研究团队开发的新一代大语言模型在多项国际基准测试中取得优异成绩。该模型在自然语言理解、知识推理等方面表现出色，将广泛应用于教育、医疗、金融等领域。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
            "category": "科技",
            "confidence": 0.98,
            "category_reason": "文章内容涉及人工智能技术突破",
            "cleaned_content": "中国科学院今日宣布，在人工智能领域取得重大突破。研究团队开发的新一代大语言模型在多项国际基准测试中取得优异成绩。该模型在自然语言理解、知识推理等方面表现出色，将广泛应用于教育、医疗、金融等领域。"
        },
        {
            "url": "https://example.com/test3",
            "title": "中国女排在世界联赛中夺冠",
            "content": "中国女排在今日进行的世界女排联赛总决赛中，以3:1战胜对手，成功夺得冠军。这是中国女排时隔三年再次获得该项赛事的冠军。教练表示，这场胜利是全队共同努力的结果，感谢全国球迷的支持。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
            "category": "体育",
            "confidence": 0.99,
            "category_reason": "文章内容涉及体育赛事和中国女排",
            "cleaned_content": "中国女排在今日进行的世界女排联赛总决赛中，以3:1战胜对手，成功夺得冠军。这是中国女排时隔三年再次获得该项赛事的冠军。教练表示，这场胜利是全队共同努力的结果，感谢全国球迷的支持。"
        },
        {
            "url": "https://example.com/test4",
            "title": "央行下调存款准备金率0.5个百分点",
            "content": "中国人民银行今日宣布，下调金融机构存款准备金率0.5个百分点。此次降准将释放长期资金约1万亿元，有助于增强金融机构资金配置能力，加大对实体经济的支持力度。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
            "category": "经济",
            "confidence": 0.95,
            "category_reason": "文章内容涉及货币政策和金融调控",
            "cleaned_content": "中国人民银行今日宣布，下调金融机构存款准备金率0.5个百分点。此次降准将释放长期资金约1万亿元，有助于增强金融机构资金配置能力，加大对实体经济的支持力度。"
        },
        {
            "url": "https://example.com/test5",
            "title": "教育部发布新高考改革方案",
            "content": "教育部今日发布新高考改革方案，进一步完善考试招生制度。新方案将在全国范围内逐步推行，旨在更加科学地选拔人才，促进学生全面发展。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
            "category": "教育",
            "confidence": 0.93,
            "category_reason": "文章内容涉及教育政策和高考改革",
            "cleaned_content": "教育部今日发布新高考改革方案，进一步完善考试招生制度。新方案将在全国范围内逐步推行，旨在更加科学地选拔人才，促进学生全面发展。"
        },
        {
            "url": "https://example.com/test6",
            "title": "某知名导演新作首映票房破亿",
            "content": "某知名导演的最新力作今日全国首映，首日票房即突破亿元大关。影片讲述了一段感人至深的故事，获得了观众和影评人的一致好评。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
            "category": "娱乐",
            "confidence": 0.88,
            "category_reason": "文章内容涉及电影和娱乐行业",
            "cleaned_content": "某知名导演的最新力作今日全国首映，首日票房即突破亿元大关。影片讲述了一段感人至深的故事，获得了观众和影评人的一致好评。"
        },
        {
            "url": "https://example.com/test7",
            "title": "联合国召开气候变化大会",
            "content": "联合国气候变化大会今日在迪拜召开，来自全球190多个国家的代表出席会议。各国领导人将共同探讨应对全球气候变化的策略和措施。",
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "is_today": True,
            "category": "国际",
            "confidence": 0.91,
            "category_reason": "文章内容涉及国际组织和全球议题",
            "cleaned_content": "联合国气候变化大会今日在迪拜召开，来自全球190多个国家的代表出席会议。各国领导人将共同探讨应对全球气候变化的策略和措施。"
        },
    ]


def main():
    """测试HTML输出器"""
    print("="*60)
    print("  测试HTML输出器")
    print("="*60)

    print("\n[1/3] 获取示例文章数据...")
    articles = get_sample_articles_with_categories()
    print(f"共 {len(articles)} 篇示例文章")

    print("\n[2/3] 生成HTML报告...")
    import os
    output_path = os.path.join(os.path.dirname(__file__), "test_report.html")
    
    HTMLOutputter.generate_html(articles, output_path)
    print(f"HTML报告已生成: {output_path}")

    print("\n[3/3] 在浏览器中打开报告...")
    file_url = HTMLOutputter.open_in_browser(output_path)
    print(f"报告地址: {file_url}")

    print("\n" + "="*60)
    print("  测试完成!")
    print("="*60)
    print("\n请在浏览器中查看生成的HTML报告。")
    print("报告包含以下功能:")
    print("  - 顶部分类导航（点击可快速跳转）")
    print("  - 文章标题带超链接（点击可打开原文）")
    print("  - 分类置信度显示（不同颜色标识）")
    print("  - 文章内容预览")


if __name__ == "__main__":
    main()
