import os
import sys
import threading
from datetime import datetime
from typing import List, Dict, Optional
from flask import Flask, render_template, request, jsonify, send_from_directory

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import DEFAULT_CATEGORIES, MODEL_CONFIGS
from data_cleaner import DataCleaner
from html_outputter import HTMLOutputter
from text_classifier import TextClassifier
from website_analyzer import WebsiteAnalyzer
from universal_crawler import UniversalCrawler
from deep_explorer import DeepExplorer
from similarity_analyzer import SimilarityAnalyzer
from correlation_cloud import CorrelationCloudGenerator
from cloud_analyzer import CloudAnalyzer

app = Flask(__name__)

task_status = {
    "running": False,
    "messages": [],
    "result": None,
    "error": None,
    "interested_categories": [],
    "correlation_cloud_data": None,
    "cloud_analysis": None,
    "classified_articles": None
}

def log_message(message):
    """记录日志消息"""
    global task_status
    timestamp = datetime.now().strftime("%H:%M:%S")
    task_status["messages"].append(f"[{timestamp}] {message}")
    print(message)

def classify_with_replacement(
    classifier: TextClassifier,
    articles: List[Dict],
    target_count: int = 15,
    delay: float = 0.5,
    log_func=None
) -> List[Dict]:
    """智能分类文章，支持分类失败时自动替换"""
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
            import time
            time.sleep(delay)

    log(f"\n{'='*60}")
    log(f"  智能分类结果统计")
    log(f"{'='*60}")
    log(f"总尝试次数: {attempt_count}")
    log(f"成功分类: {len(classified_articles)} 篇")
    log(f"分类失败: {len(failed_articles)} 篇")

    if len(classified_articles) < target_count:
        log(f"\n警告: 未能达到目标分类数量 ({len(classified_articles)}/{target_count})")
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

def run_crawler_task(user_input: str, interested_categories: list = None):
    """后台执行爬虫任务"""
    global task_status
    
    if interested_categories is None:
        interested_categories = []
    
    try:
        log_message(f"\n正在分析用户输入: {user_input}")
        log_message("="*60)
        
        if interested_categories:
            log_message(f"用户感兴趣的领域: {', '.join(interested_categories)}")
            log_message("="*60)

        analyzer = WebsiteAnalyzer()
        website_info = analyzer.analyze(user_input)

        if not website_info:
            task_status["error"] = "无法分析用户输入，请检查输入是否正确"
            task_status["running"] = False
            return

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
        if interested_categories:
            log_message(f"感兴趣领域: {', '.join(interested_categories)}")
        log_message("="*60)

        log_message("\n[步骤 1/6] 初始化模块...")
        try:
            cleaner = DataCleaner()
            classifier = TextClassifier(
                max_retries=3,
                retry_delay=2.0,
                timeout=90
            )
        except ValueError as e:
            task_status["error"] = f"API配置错误: {e}\n请在 .env 文件中配置 API_KEY"
            task_status["running"] = False
            return

        log_message(f"\n[步骤 2/6] 抓取网站文章...")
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

        log_message(f"\n[步骤 3/6] 清洗数据...")
        cleaned_articles = cleaner.clean_articles(all_articles)
        log_message(f"成功清洗 {len(cleaned_articles)} 篇文章")

        log_message(f"\n[步骤 4/6] 文本分类...")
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

        log_message(f"\n[步骤 5/7] 生成战略分析报告...")
        news_summary = classifier.summarize(
            classified_articles, 
            interested_categories=interested_categories,
            website_name=website_name
        )
        
        if news_summary:
            log_message("\n" + "="*60)
            log_message("  📋 新闻简报")
            log_message("="*60)
            log_message(news_summary)
        else:
            log_message("  新闻简报生成失败（API调用失败或未配置API密钥）")

        task_status["classified_articles"] = classified_articles

        correlation_cloud_data = None
        cloud_analysis = None
        
        log_message(f"\n[步骤 6/7] 生成相关性云图...")
        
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
                task_status["correlation_cloud_data"] = correlation_cloud_data
                log_message(f"  云图生成完成: {len(cloud_data.nodes)} 个节点, {len(cloud_data.edges)} 条边")
            else:
                log_message("  云图生成失败或文章数量不足")
            
            if correlation_cloud_data:
                log_message(f"\n[步骤 7/7] 生成云图深度分析...")
                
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
                        task_status["cloud_analysis"] = cloud_analysis
                        log_message("  云图分析完成")
                    else:
                        log_message("  云图分析失败")
                except Exception as e:
                    log_message(f"  云图分析出错: {e}")
            else:
                log_message(f"\n[步骤 7/7] 跳过云图分析（无云图数据）")
        
        except Exception as e:
            log_message(f"  云图生成出错: {e}")
            import traceback
            log_message(traceback.format_exc())

        log_message(f"\n[最终步骤] 生成可视化HTML报告...")

        html_output_path = os.path.join(os.path.dirname(__file__), "news_report.html")
        website_description = website_info.get("description", "自动抓取与智能分类")
        HTMLOutputter.generate_html(
            classified_articles, 
            html_output_path,
            website_name=website_name,
            website_url=website_url,
            website_description=website_description,
            news_summary=news_summary,
            interested_categories=interested_categories,
            correlation_cloud_data=correlation_cloud_data,
            cloud_analysis=cloud_analysis
        )
        log_message(f"HTML报告已生成: {html_output_path}")

        log_message("\n" + "="*60)
        log_message("  执行完成!")
        log_message("="*60)

        task_status["result"] = {
            "website_name": website_name,
            "website_url": website_url,
            "article_count": len(classified_articles),
            "report_path": "news_report.html",
            "has_correlation_cloud": correlation_cloud_data is not None,
            "has_cloud_analysis": cloud_analysis is not None
        }

    except Exception as e:
        task_status["error"] = f"执行出错: {str(e)}"
        import traceback
        log_message(traceback.format_exc())
    finally:
        task_status["running"] = False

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

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/start', methods=['POST'])
def start_crawler():
    """启动爬虫任务"""
    global task_status
    
    data = request.get_json()
    user_input = data.get('website', '').strip()
    interested_categories = data.get('interested_categories', [])
    
    if not user_input:
        return jsonify({
            'success': False,
            'message': '请输入网站名或网址'
        })
    
    if task_status['running']:
        return jsonify({
            'success': False,
            'message': '任务正在执行中，请稍候'
        })
    
    task_status = {
        'running': True,
        'messages': [],
        'result': None,
        'error': None,
        'interested_categories': interested_categories
    }
    
    thread = threading.Thread(target=run_crawler_task, args=(user_input, interested_categories))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'success': True,
        'message': '任务已启动'
    })

@app.route('/api/status')
def get_status():
    """获取任务状态"""
    return jsonify(task_status)

@app.route('/api/clear')
def clear_status():
    """清除任务状态"""
    global task_status
    if not task_status['running']:
        task_status = {
            'running': False,
            'messages': [],
            'result': None,
            'error': None
        }
    return jsonify({'success': True})

@app.route('/report/<path:filename>')
def serve_report(filename):
    """提供报告文件"""
    return send_from_directory(os.path.dirname(__file__), filename)

@app.route('/deep-explore')
def deep_explore_page():
    """深度探索页面"""
    article_url = request.args.get('url', '')
    article_title = request.args.get('title', '')
    
    if not article_title:
        return render_template('deep_explore_error.html', 
                             title="参数错误", 
                             message="缺少文章标题参数")
    
    print("\n" + "="*60)
    print("  深度探索页面请求")
    print("="*60)
    print(f"文章标题: {article_title}")
    print(f"文章URL: {article_url}")
    print("="*60 + "\n")
    
    try:
        explorer = DeepExplorer()
    except ValueError as e:
        return render_template('deep_explore_error.html',
                             title="API配置错误",
                             message=str(e))
    
    related_articles = explorer.search_related_articles(
        article_url=article_url,
        article_title=article_title,
        max_articles=5,
        days_back=5
    )
    
    summary = explorer.generate_development_summary(
        related_articles=related_articles,
        original_title=article_title
    )
    
    print("\n[深度探索] 完成!")
    print(f"  找到相关文章: {len(related_articles)} 篇")
    print(f"  生成发展脉络分析: {'是' if summary else '否'}")
    
    return render_template('deep_explore.html',
                         original_title=article_title,
                         original_url=article_url,
                         related_articles=related_articles,
                         summary=summary)

@app.route('/api/deep-explore', methods=['POST'])
def deep_explore():
    """深度探索API - 搜索相关新闻并生成发展脉络分析"""
    try:
        data = request.get_json()
        article_url = data.get('article_url', '')
        article_title = data.get('article_title', '')
        
        if not article_title:
            return jsonify({
                'success': False,
                'message': '缺少文章标题'
            })
        
        print("\n" + "="*60)
        print("  深度探索请求")
        print("="*60)
        print(f"文章标题: {article_title}")
        print(f"文章URL: {article_url}")
        print("="*60 + "\n")
        
        try:
            explorer = DeepExplorer()
        except ValueError as e:
            return jsonify({
                'success': False,
                'message': f'API配置错误: {e}'
            })
        
        related_articles = explorer.search_related_articles(
            article_url=article_url,
            article_title=article_title,
            max_articles=5,
            days_back=5
        )
        
        articles_for_response = []
        for article in related_articles:
            articles_for_response.append({
                'url': article.get('url', ''),
                'title': article.get('title', ''),
                'preview': article.get('preview', ''),
                'publish_time': article.get('publish_time', ''),
                'relevance': article.get('relevance', 0)
            })
        
        summary = explorer.generate_development_summary(
            related_articles=related_articles,
            original_title=article_title
        )
        
        print("\n[深度探索] 完成!")
        print(f"  找到相关文章: {len(related_articles)} 篇")
        print(f"  生成发展脉络分析: {'是' if summary else '否'}")
        
        return jsonify({
            'success': True,
            'related_articles': articles_for_response,
            'summary': summary
        })
        
    except Exception as e:
        import traceback
        print(f"深度探索出错: {e}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'深度探索失败: {str(e)}'
        })

@app.route('/api/config')
def get_config():
    """获取当前API配置"""
    from config import MODEL_PROVIDER, API_KEY, MODEL_NAME, API_BASE_URL
    
    config_info = {
        'success': True,
        'model_provider': MODEL_PROVIDER,
        'api_key_configured': bool(API_KEY and API_KEY.strip()),
        'model_name': MODEL_NAME,
        'api_base_url': API_BASE_URL,
        'available_providers': list(MODEL_CONFIGS.keys()),
        'provider_info': {
            provider: {
                'default_model': config['default_model'],
                'default_base_url': config['default_base_url']
            }
            for provider, config in MODEL_CONFIGS.items()
        }
    }
    
    return jsonify(config_info)

@app.route('/api/config/save', methods=['POST'])
def save_config():
    """保存API配置到.env文件"""
    try:
        data = request.get_json()
        model_provider = data.get('model_provider', '').strip()
        api_key = data.get('api_key', '').strip()
        model_name = data.get('model_name', '').strip()
        api_base_url = data.get('api_base_url', '').strip()
        
        if not model_provider:
            return jsonify({
                'success': False,
                'message': '请选择模型提供商'
            })
        
        if model_provider not in MODEL_CONFIGS:
            return jsonify({
                'success': False,
                'message': f'不支持的模型提供商: {model_provider}'
            })
        
        env_path = os.path.join(os.path.dirname(__file__), '.env')
        
        env_lines = []
        if os.path.exists(env_path):
            with open(env_path, 'r', encoding='utf-8') as f:
                env_lines = f.readlines()
        
        updates = {
            'MODEL_PROVIDER': model_provider,
        }
        
        if api_key:
            updates['API_KEY'] = api_key
        
        if model_name:
            updates['MODEL_NAME'] = model_name
        
        if api_base_url:
            updates['API_BASE_URL'] = api_base_url
        
        result_lines = []
        updated_keys = set()
        
        for line in env_lines:
            line_stripped = line.strip()
            if line_stripped and not line_stripped.startswith('#'):
                if '=' in line_stripped:
                    key = line_stripped.split('=')[0].strip()
                    if key in updates:
                        result_lines.append(f"{key}={updates[key]}\n")
                        updated_keys.add(key)
                        continue
            
            result_lines.append(line)
        
        for key, value in updates.items():
            if key not in updated_keys:
                result_lines.append(f"{key}={value}\n")
        
        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(result_lines)
        
        return jsonify({
            'success': True,
            'message': '配置已保存'
        })
        
    except Exception as e:
        import traceback
        print(f"保存配置出错: {e}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'保存配置失败: {str(e)}'
        })

@app.route('/api/config/test', methods=['POST'])
def test_config():
    """测试API配置是否有效"""
    try:
        data = request.get_json()
        model_provider = data.get('model_provider', '').strip()
        api_key = data.get('api_key', '').strip()
        model_name = data.get('model_name', '').strip()
        api_base_url = data.get('api_base_url', '').strip()
        
        if not api_key:
            return jsonify({
                'success': False,
                'message': '请输入API密钥'
            })
        
        if model_provider not in MODEL_CONFIGS:
            return jsonify({
                'success': False,
                'message': f'不支持的模型提供商: {model_provider}'
            })
        
        config = MODEL_CONFIGS[model_provider]
        base_url = api_base_url or config['default_base_url']
        model = model_name or config['default_model']
        
        import requests
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": "请回复'测试成功'四个字"
                }
            ],
            "max_tokens": 20,
        }
        
        url = f"{base_url.rstrip('/')}/chat/completions"
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                return jsonify({
                    'success': True,
                    'message': 'API测试成功，配置有效'
                })
        
        return jsonify({
            'success': False,
            'message': f'API测试失败，状态码: {response.status_code}'
        })
        
    except Exception as e:
        import traceback
        print(f"测试配置出错: {e}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'API测试失败: {str(e)}'
        })

@app.route('/api/correlation-cloud')
def get_correlation_cloud():
    """获取相关性云图数据"""
    global task_status
    
    cloud_data = task_status.get('correlation_cloud_data')
    if cloud_data is None:
        return jsonify({
            'success': False,
            'message': '没有云图数据，请先执行爬虫任务'
        })
    
    return jsonify({
        'success': True,
        'correlation_cloud': cloud_data
    })

@app.route('/api/cloud-analysis')
def get_cloud_analysis():
    """获取云图深度分析结果"""
    global task_status
    
    analysis = task_status.get('cloud_analysis')
    if analysis is None:
        return jsonify({
            'success': False,
            'message': '没有云图分析数据，请先执行爬虫任务'
        })
    
    return jsonify({
        'success': True,
        'cloud_analysis': analysis
    })

@app.route('/api/regenerate-cloud', methods=['POST'])
def regenerate_cloud():
    """重新生成相关性云图"""
    global task_status
    
    if task_status['running']:
        return jsonify({
            'success': False,
            'message': '任务正在执行中，请稍候'
        })
    
    classified_articles = task_status.get('classified_articles')
    if not classified_articles:
        return jsonify({
            'success': False,
            'message': '没有可用的文章数据，请先执行爬虫任务'
        })
    
    try:
        log_message("\n" + "="*60)
        log_message("  重新生成相关性云图")
        log_message("="*60)
        
        data = request.get_json() or {}
        similarity_threshold = data.get('similarity_threshold', 0.65)
        use_domain_only = data.get('use_domain_only', False)
        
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
        log_message(f"  相似度阈值: {similarity_threshold}")
        log_message(f"  仅使用领域相似度: {'是' if use_domain_only else '否'}")
        
        cloud_data = cloud_generator.generate_cloud(
            articles=classified_articles,
            related_articles=related_articles,
            similarity_threshold=similarity_threshold,
            use_domain_only=use_domain_only
        )
        
        correlation_cloud_data = None
        cloud_analysis = None
        
        if cloud_data:
            correlation_cloud_data = cloud_data.to_dict()
            task_status["correlation_cloud_data"] = correlation_cloud_data
            log_message(f"  云图生成完成: {len(cloud_data.nodes)} 个节点, {len(cloud_data.edges)} 条边")
            
            log_message("  正在生成云图深度分析...")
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
                    task_status["cloud_analysis"] = cloud_analysis
                    log_message("  云图分析完成")
                else:
                    log_message("  云图分析失败")
            except Exception as e:
                log_message(f"  云图分析出错: {e}")
        
        log_message("  重新生成完成!")
        log_message("="*60 + "\n")
        
        return jsonify({
            'success': True,
            'has_correlation_cloud': correlation_cloud_data is not None,
            'has_cloud_analysis': cloud_analysis is not None,
            'message': '云图已重新生成'
        })
        
    except Exception as e:
        import traceback
        log_message(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'重新生成云图失败: {str(e)}'
        })

if __name__ == '__main__':
    import socket
    
    def find_available_port(start_port=5000, max_attempts=10):
        """查找可用端口"""
        for port in range(start_port, start_port + max_attempts):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(('', port))
                    return port
            except OSError:
                continue
        return None
    
    port = find_available_port(5000)
    
    if port is None:
        print("错误: 未找到可用端口，请手动指定端口")
        sys.exit(1)
    
    print("="*60)
    print("  互联网内容爬虫与分类系统 - Web界面")
    print(f"  当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    if port != 5000:
        print(f"\n⚠️  端口 5000 被占用，已自动切换到端口 {port}")
    
    print(f"\n请在浏览器中访问: http://localhost:{port}")
    print("\n支持的输入格式:")
    print("  - 网站名: 如 '新华网'、'人民网'、'腾讯新闻'")
    print("  - 完整URL: 如 'https://www.baidu.com'")
    print("  - 描述性文字: 如 '科技新闻网站'")
    print("\n按 Ctrl+C 停止服务器")
    print("="*60)
    
    app.run(host='0.0.0.0', port=port, debug=False)
