# -*- coding: utf-8 -*-
import sys
import io
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("="*60)
print("  模块功能测试")
print(f"  测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("="*60)

test_results = []


def test_config():
    """测试配置模块"""
    print("\n[测试 1/5] 配置模块...")
    try:
        from config import (
            XINHUA_BASE_URL,
            DEFAULT_CATEGORIES,
            MODEL_PROVIDER,
            get_model_config
        )
        
        assert XINHUA_BASE_URL == "https://www.xinhuanet.com", "新华网URL配置错误"
        assert len(DEFAULT_CATEGORIES) == 10, "默认分类数量应为10个"
        assert "政治" in DEFAULT_CATEGORIES, "分类应包含政治"
        assert "经济" in DEFAULT_CATEGORIES, "分类应包含经济"
        
        config = get_model_config()
        assert "provider" in config, "配置应包含provider"
        assert "model_name" in config, "配置应包含model_name"
        
        print("  [OK] 配置模块测试通过")
        print(f"    - 新华网URL: {XINHUA_BASE_URL}")
        print(f"    - 分类数量: {len(DEFAULT_CATEGORIES)}")
        print(f"    - 模型提供商: {config['provider']}")
        print(f"    - 默认模型: {config['model_name']}")
        test_results.append(("配置模块", True, ""))
        return True
    except Exception as e:
        print(f"  [FAIL] 配置模块测试失败: {e}")
        test_results.append(("配置模块", False, str(e)))
        return False


def test_data_cleaner():
    """测试数据清洗模块"""
    print("\n[测试 2/5] 数据清洗模块...")
    try:
        from data_cleaner import DataCleaner
        
        cleaner = DataCleaner(max_length=2000)
        
        test_article = {
            "url": "https://example.com/test",
            "title": "<h1>国务院发布&nbsp;2024年经济政策</h1>",
            "content": "点击观看视频\n\n<p>这是文章正文内容，包含一些特殊字符◆●■。</p>\n\n来源：新华网\n编辑：张三",
            "publish_time": "2026-04-25 10:00",
            "is_today": True,
        }
        
        cleaned = cleaner.clean_article(test_article)
        
        assert cleaned is not None, "清洗结果不应为None"
        assert "cleaned_title" in cleaned, "应包含cleaned_title"
        assert "cleaned_content" in cleaned, "应包含cleaned_content"
        assert "combined_text" in cleaned, "应包含combined_text"
        
        assert "<h1>" not in cleaned["cleaned_title"], "标题中的HTML标签应被移除"
        assert "&nbsp;" not in cleaned["cleaned_title"], "HTML实体应被移除"
        assert "点击观看视频" not in cleaned["cleaned_content"], "冗余短语应被移除"
        assert "来源：新华网" not in cleaned["cleaned_content"], "来源信息应被移除"
        
        print("  [OK] 数据清洗模块测试通过")
        print(f"    - 原始标题: {test_article['title'][:50]}...")
        print(f"    - 清洗后标题: {cleaned['cleaned_title']}")
        test_results.append(("数据清洗模块", True, ""))
        return True
    except Exception as e:
        print(f"  [FAIL] 数据清洗模块测试失败: {e}")
        test_results.append(("数据清洗模块", False, str(e)))
        return False


def test_text_classifier_prompt():
    """测试文本分类提示词"""
    print("\n[测试 3/5] 文本分类提示词...")
    try:
        from text_classifier import CLASSIFICATION_PROMPT
        
        assert "新闻内容分类专家" in CLASSIFICATION_PROMPT, "提示词应包含角色定义"
        assert "JSON格式" in CLASSIFICATION_PROMPT, "提示词应要求JSON输出"
        assert "category" in CLASSIFICATION_PROMPT, "提示词应包含category字段"
        assert "confidence" in CLASSIFICATION_PROMPT, "提示词应包含confidence字段"
        assert "reason" in CLASSIFICATION_PROMPT, "提示词应包含reason字段"
        
        print("  [OK] 文本分类提示词测试通过")
        print(f"    - 提示词长度: {len(CLASSIFICATION_PROMPT)} 字符")
        test_results.append(("文本分类提示词", True, ""))
        return True
    except Exception as e:
        print(f"  [FAIL] 文本分类提示词测试失败: {e}")
        test_results.append(("文本分类提示词", False, str(e)))
        return False


def test_output_formatter():
    """测试输出格式化器"""
    print("\n[测试 4/5] 输出格式化器...")
    try:
        from main import OutputFormatter
        
        test_article = {
            "url": "https://example.com/test1",
            "title": "测试文章标题",
            "content": "这是测试文章的内容。",
            "cleaned_title": "测试文章标题",
            "cleaned_content": "这是测试文章的内容。",
            "combined_text": "标题：测试文章标题\n\n内容：这是测试文章的内容。",
            "publish_time": "2026-04-25 10:00",
            "is_today": True,
            "category": "经济",
            "confidence": 0.95,
            "category_reason": "文章内容涉及经济政策。",
        }
        
        formatted = OutputFormatter.format_article(test_article, 1)
        
        assert "第 1 篇" in formatted, "输出应包含文章序号"
        assert "测试文章标题" in formatted, "输出应包含标题"
        assert "https://example.com/test1" in formatted, "输出应包含链接"
        assert "经济" in formatted, "输出应包含分类"
        assert "95.00%" in formatted, "输出应包含置信度"
        
        summary = OutputFormatter.format_summary([test_article])
        
        assert "分类汇总" in summary, "汇总输出应包含标题"
        assert "经济: 1 篇" in summary, "汇总应包含分类统计"
        
        print("  [OK] 输出格式化器测试通过")
        print(f"    - 单篇文章格式化长度: {len(formatted)} 字符")
        test_results.append(("输出格式化器", True, ""))
        return True
    except Exception as e:
        print(f"  [FAIL] 输出格式化器测试失败: {e}")
        test_results.append(("输出格式化器", False, str(e)))
        return False


def test_crawler_basic():
    """测试爬虫基础功能"""
    print("\n[测试 5/5] 爬虫基础功能...")
    try:
        from crawler import XinhuaCrawler
        
        crawler = XinhuaCrawler()
        
        test_urls = [
            "https://www.xinhuanet.com/politics/2026-04-25/c_123456789.htm",
            "https://www.news.cn/tech/20260425/63fd408ee9a048e4956d6cd65dc8ca12/c.html",
            "https://www.news.cn/fortune/20260425/fd25b95fae6e42e39688b07abbcf4ddc/c.html",
        ]
        
        invalid_urls = [
            "https://www.xinhuanet.com/photo/test.htm",
            "https://www.xinhuanet.com/video/test.htm",
            "https://www.example.com/test.htm",
        ]
        
        for url in test_urls:
            assert crawler._is_valid_article_url(url), f"有效URL应被识别: {url}"
        
        for url in invalid_urls:
            assert not crawler._is_valid_article_url(url), f"无效URL应被过滤: {url}"
        
        today_str = datetime.now().strftime("%Y-%m-%d")
        today_short = datetime.now().strftime("%Y%m%d")
        
        test_date = today_str + " 10:00"
        normalized = crawler._normalize_time(test_date)
        test_url = f"https://www.news.cn/tech/{today_short}/abc123/c.html"
        is_today = crawler._is_today_article(normalized, test_url)
        assert is_today == True, f"今日日期应被识别"
        
        print("  [OK] 爬虫基础功能测试通过")
        print(f"    - 有效URL测试: {len(test_urls)} 个通过")
        print(f"    - 无效URL测试: {len(invalid_urls)} 个正确过滤")
        test_results.append(("爬虫基础功能", True, ""))
        return True
    except Exception as e:
        print(f"  [FAIL] 爬虫基础功能测试失败: {e}")
        test_results.append(("爬虫基础功能", False, str(e)))
        return False


def print_test_summary():
    """打印测试汇总"""
    print("\n" + "="*60)
    print("  测试汇总")
    print("="*60)
    
    passed = sum(1 for _, result, _ in test_results if result)
    failed = len(test_results) - passed
    
    for name, result, error in test_results:
        status = "[OK] 通过" if result else "[FAIL] 失败"
        print(f"  {name}: {status}")
        if error:
            print(f"    错误: {error}")
    
    print("\n" + "-"*60)
    print(f"  总计: {passed}/{len(test_results)} 项通过")
    
    if failed == 0:
        print("  [OK] 所有测试通过!")
    else:
        print(f"  [FAIL] {failed} 项测试失败!")
    print("="*60)
    
    return failed == 0


if __name__ == "__main__":
    test_config()
    test_data_cleaner()
    test_text_classifier_prompt()
    test_output_formatter()
    test_crawler_basic()
    
    success = print_test_summary()
    sys.exit(0 if success else 1)
