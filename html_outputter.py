import os
from datetime import datetime
from urllib.parse import quote


class HTMLOutputter:
    """HTML输出器"""

    HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{website_name}}今日文章分类汇总</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: #fff;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #fff;
            padding: 30px;
            text-align: center;
        }

        .header h1 {
            font-size: 2rem;
            margin-bottom: 10px;
            font-weight: 600;
        }

        .header .subtitle {
            font-size: 0.95rem;
            opacity: 0.8;
        }

        .header .stats {
            margin-top: 15px;
            padding: 10px 20px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            display: inline-block;
        }

        .nav-section {
            background: #f8f9fa;
            padding: 20px 30px;
            border-bottom: 1px solid #e9ecef;
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .nav-title {
            font-size: 1rem;
            font-weight: 600;
            color: #495057;
            margin-bottom: 12px;
        }

        .nav-links {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }

        .nav-link {
            padding: 8px 16px;
            background: #fff;
            border: 1px solid #dee2e6;
            border-radius: 20px;
            color: #495057;
            text-decoration: none;
            font-size: 0.9rem;
            transition: all 0.3s ease;
            cursor: pointer;
        }

        .nav-link:hover {
            background: #667eea;
            color: #fff;
            border-color: #667eea;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }

        .content {
            padding: 30px;
        }

        .category-section {
            margin-bottom: 40px;
        }

        .category-header {
            display: flex;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }

        .category-badge {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 1.1rem;
            font-weight: 600;
            margin-right: 15px;
        }

        .category-count {
            background: #e9ecef;
            color: #495057;
            padding: 4px 12px;
            border-radius: 15px;
            font-size: 0.85rem;
        }

        .articles-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 20px;
        }

        .article-card {
            background: #fff;
            border: 1px solid #e9ecef;
            border-radius: 10px;
            padding: 20px;
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }

        .article-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 4px;
            height: 100%;
            background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
        }

        .article-card:hover {
            box-shadow: 0 8px 25px rgba(0, 0, 0, 0.1);
            transform: translateY(-3px);
            border-color: #667eea;
        }

        .article-title {
            font-size: 1rem;
            font-weight: 600;
            margin-bottom: 12px;
            line-height: 1.5;
        }

        .article-title a {
            color: #1a1a2e;
            text-decoration: none;
            transition: color 0.3s ease;
        }

        .article-title a:hover {
            color: #667eea;
        }

        .article-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            font-size: 0.8rem;
            color: #6c757d;
        }

        .meta-item {
            display: flex;
            align-items: center;
            gap: 5px;
        }

        .meta-badge {
            background: #f8f9fa;
            padding: 4px 10px;
            border-radius: 12px;
        }

        .confidence-high {
            background: #d4edda;
            color: #155724;
        }

        .confidence-medium {
            background: #fff3cd;
            color: #856404;
        }

        .confidence-low {
            background: #f8d7da;
            color: #721c24;
        }

        .article-preview {
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px dashed #e9ecef;
            font-size: 0.85rem;
            color: #6c757d;
            line-height: 1.6;
            display: -webkit-box;
            -webkit-line-clamp: 3;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }

        .article-actions {
            margin-top: 15px;
            padding-top: 12px;
            border-top: 1px solid #e9ecef;
        }

        .deep-explore-btn {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 8px 16px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            border: none;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .deep-explore-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        }

        .deep-explore-btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }

        .modal-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.6);
            display: none;
            align-items: center;
            justify-content: center;
            z-index: 2000;
            padding: 20px;
        }

        .modal-overlay.active {
            display: flex;
        }

        .modal-container {
            background: #fff;
            border-radius: 16px;
            max-width: 900px;
            width: 100%;
            max-height: 90vh;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }

        .modal-header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #fff;
            padding: 20px 25px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .modal-title {
            font-size: 1.3rem;
            font-weight: 600;
        }

        .modal-close-btn {
            background: rgba(255, 255, 255, 0.1);
            border: none;
            color: #fff;
            width: 36px;
            height: 36px;
            border-radius: 50%;
            cursor: pointer;
            font-size: 1.2rem;
            transition: background 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .modal-close-btn:hover {
            background: rgba(255, 255, 255, 0.2);
        }

        .modal-body {
            padding: 25px;
            overflow-y: auto;
            flex: 1;
        }

        .modal-loading {
            text-align: center;
            padding: 40px;
        }

        .modal-loading .spinner {
            width: 48px;
            height: 48px;
            border: 3px solid rgba(102, 126, 234, 0.2);
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 20px;
        }

        .modal-loading p {
            color: #667eea;
            font-size: 1rem;
            font-weight: 500;
        }

        .timeline-section {
            margin-bottom: 30px;
        }

        .timeline-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }

        .timeline-title {
            font-size: 1.1rem;
            font-weight: 600;
            color: #1a1a2e;
        }

        .timeline-count {
            background: #e9ecef;
            padding: 4px 12px;
            border-radius: 15px;
            font-size: 0.85rem;
            color: #495057;
        }

        .timeline-items {
            position: relative;
            padding-left: 30px;
        }

        .timeline-items::before {
            content: '';
            position: absolute;
            left: 8px;
            top: 5px;
            bottom: 5px;
            width: 2px;
            background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
        }

        .timeline-item {
            position: relative;
            margin-bottom: 25px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 10px;
            border-left: 3px solid #667eea;
        }

        .timeline-item::before {
            content: '';
            position: absolute;
            left: -34px;
            top: 20px;
            width: 14px;
            height: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 50%;
            border: 3px solid #fff;
            box-shadow: 0 0 0 2px #667eea;
        }

        .timeline-date {
            font-size: 0.8rem;
            color: #667eea;
            font-weight: 600;
            margin-bottom: 8px;
        }

        .timeline-title-item {
            font-size: 0.95rem;
            font-weight: 600;
            color: #1a1a2e;
            margin-bottom: 8px;
        }

        .timeline-title-item a {
            color: #1a1a2e;
            text-decoration: none;
            transition: color 0.3s ease;
        }

        .timeline-title-item a:hover {
            color: #667eea;
        }

        .timeline-preview {
            font-size: 0.85rem;
            color: #6c757d;
            line-height: 1.5;
        }

        .summary-container {
            background: linear-gradient(135deg, #fff5f5 0%, #fff0f6 100%);
            border-radius: 12px;
            padding: 20px;
            border-left: 4px solid #e91e63;
            margin-top: 20px;
        }

        .summary-label {
            font-size: 0.9rem;
            font-weight: 600;
            color: #e91e63;
            margin-bottom: 10px;
        }

        .summary-content {
            font-size: 0.9rem;
            line-height: 1.7;
            color: #333;
            white-space: pre-wrap;
        }

        .error-container {
            text-align: center;
            padding: 40px;
            color: #dc3545;
        }

        .error-container .error-icon {
            font-size: 3rem;
            margin-bottom: 15px;
        }

        .error-container .error-message {
            font-size: 1rem;
            line-height: 1.6;
        }

        .summary-section {
            margin-bottom: 40px;
            background: linear-gradient(135deg, #fff5f5 0%, #fff0f6 100%);
            border-radius: 12px;
            padding: 25px;
            border-left: 4px solid #e91e63;
        }

        .summary-header {
            display: flex;
            align-items: center;
            margin-bottom: 15px;
        }

        .summary-badge {
            background: linear-gradient(135deg, #e91e63 0%, #9c27b0 100%);
            color: #fff;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 1.1rem;
            font-weight: 600;
            margin-right: 15px;
        }

        .summary-content {
            font-size: 0.95rem;
            line-height: 1.8;
            color: #333;
            white-space: pre-wrap;
            background: rgba(255, 255, 255, 0.6);
            padding: 20px;
            border-radius: 8px;
        }

        .summary-empty {
            color: #999;
            font-style: italic;
            text-align: center;
            padding: 20px;
        }

        .footer {
            background: #f8f9fa;
            padding: 20px;
            text-align: center;
            color: #6c757d;
            font-size: 0.85rem;
            border-top: 1px solid #e9ecef;
        }

        .back-to-top {
            position: fixed;
            bottom: 30px;
            right: 30px;
            width: 50px;
            height: 50px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            border: none;
            border-radius: 50%;
            cursor: pointer;
            font-size: 1.2rem;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s ease;
            z-index: 1000;
        }

        .back-to-top.visible {
            opacity: 1;
            visibility: visible;
        }

        .back-to-top:hover {
            transform: translateY(-3px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5);
        }

        @media (max-width: 768px) {
            body {
                padding: 10px;
            }

            .header h1 {
                font-size: 1.5rem;
            }

            .articles-grid {
                grid-template-columns: 1fr;
            }

            .nav-links {
                gap: 8px;
            }

            .nav-link {
                padding: 6px 12px;
                font-size: 0.85rem;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📰 {{website_name}}今日文章分类汇总</h1>
            <div class="subtitle">{{website_description}}</div>
            <div class="stats">
                <span>📅 统计时间: {{generate_time}}</span>
                <span style="margin-left: 20px;">📄 共 {{total_count}} 篇文章</span>
                <span style="margin-left: 20px;">🏷️ {{category_count}} 个分类</span>
            </div>
        </div>

        <div class="nav-section">
            <div class="nav-title">📑 分类导航（点击快速跳转）</div>
            <div class="nav-links">
                {{category_nav_links}}
            </div>
        </div>

        <div class="content">
            {{category_sections}}
            {{summary_section}}
        </div>

        <div class="footer">
            <p>🤖 由互联网内容爬虫与智能分类系统自动生成</p>
            <p style="margin-top: 5px;">数据来源: {{website_name}} ({{website_url}})</p>
        </div>
    </div>

    <button class="back-to-top" onclick="window.scrollTo({top: 0, behavior: 'smooth'})">
        ↑
    </button>

    <div class="modal-overlay" id="deepExploreModal">
        <div class="modal-container">
            <div class="modal-header">
                <span class="modal-title">🔍 深度探索 - 发展脉络分析</span>
                <button class="modal-close-btn" onclick="closeDeepExploreModal()">&times;</button>
            </div>
            <div class="modal-body" id="modalBody">
            </div>
        </div>
    </div>

    <script>
        document.addEventListener('DOMContentLoaded', function() {
            const backToTopBtn = document.querySelector('.back-to-top');
            
            window.addEventListener('scroll', function() {
                if (window.scrollY > 300) {
                    backToTopBtn.classList.add('visible');
                } else {
                    backToTopBtn.classList.remove('visible');
                }
            });

            document.querySelectorAll('a[href^="#"]').forEach(function(anchor) {
                anchor.addEventListener('click', function(e) {
                    e.preventDefault();
                    var target = document.querySelector(this.getAttribute('href'));
                    if (target) {
                        target.scrollIntoView({
                            behavior: 'smooth',
                            block: 'start'
                        });
                    }
                });
            });

            document.addEventListener('click', function(e) {
                const button = e.target.closest('.deep-explore-btn');
                if (button) {
                    const url = button.getAttribute('data-url');
                    const title = button.getAttribute('data-title');
                    openDeepExploreModal(url, title);
                }
            });

            const modalOverlay = document.getElementById('deepExploreModal');
            if (modalOverlay) {
                modalOverlay.addEventListener('click', function(e) {
                    if (e.target === this) {
                        closeDeepExploreModal();
                    }
                });
            }

            const closeBtn = modalOverlay ? modalOverlay.querySelector('.modal-close-btn') : null;
            if (closeBtn) {
                closeBtn.addEventListener('click', closeDeepExploreModal);
            }
        });

        function openDeepExploreModal(url, title) {
            const modal = document.getElementById('deepExploreModal');
            const modalBody = document.getElementById('modalBody');
            
            if (!modal || !modalBody) {
                console.error('Modal elements not found');
                return;
            }
            
            modal.classList.add('active');
            
            modalBody.innerHTML = `
                <div class="modal-loading">
                    <div class="spinner"></div>
                    <p>正在搜索近五天的相关新闻...</p>
                    <p style="font-size: 0.85rem; color: #6c757d; margin-top: 10px;">
                        文章标题: ${title}
                    </p>
                </div>
            `;
            
            fetchDeepExploreData(url, title);
        }

        function closeDeepExploreModal() {
            const modal = document.getElementById('deepExploreModal');
            if (modal) {
                modal.classList.remove('active');
            }
        }

        async function fetchDeepExploreData(url, title) {
            const modalBody = document.getElementById('modalBody');
            
            if (!modalBody) {
                console.error('Modal body not found');
                return;
            }
            
            try {
                const response = await fetch('/api/deep-explore', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        article_url: url,
                        article_title: title
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    renderDeepExploreResult(data);
                } else {
                    renderDeepExploreError(data.message || '深度探索失败');
                }
            } catch (error) {
                console.error('Deep explore error:', error);
                renderDeepExploreError('网络错误，请稍后重试');
            }
        }

        function renderDeepExploreResult(data) {
            const modalBody = document.getElementById('modalBody');
            const relatedArticles = data.related_articles || [];
            const summary = data.summary;
            
            let html = '';
            
            if (relatedArticles.length > 0) {
                html += `
                    <div class="timeline-section">
                        <div class="timeline-header">
                            <span class="timeline-title">📰 近五天相关新闻</span>
                            <span class="timeline-count">${relatedArticles.length} 篇</span>
                        </div>
                        <div class="timeline-items">
                `;
                
                const sortedArticles = relatedArticles.sort((a, b) => {
                    return new Date(b.publish_time || 0) - new Date(a.publish_time || 0);
                });
                
                for (const article of sortedArticles) {
                    const publishTime = article.publish_time || '未知时间';
                    const articleUrl = article.url || '#';
                    const articleTitle = article.title || '无标题';
                    const preview = article.preview || '';
                    
                    html += `
                        <div class="timeline-item">
                            <div class="timeline-date">${publishTime}</div>
                            <div class="timeline-title-item">
                                <a href="${articleUrl}" target="_blank">${articleTitle}</a>
                            </div>
                            ${preview ? `<div class="timeline-preview">${preview}</div>` : ''}
                        </div>
                    `;
                }
                
                html += `
                        </div>
                    </div>
                `;
            }
            
            if (summary) {
                html += `
                    <div class="summary-container">
                        <div class="summary-label">🤖 AI发展脉络分析</div>
                        <div class="summary-content">${summary.replace(/\n/g, '<br>')}</div>
                    </div>
                `;
            }
            
            if (!relatedArticles.length && !summary) {
                html = `
                    <div class="error-container">
                        <div class="error-icon">😔</div>
                        <div class="error-message">未找到相关的新闻报道</div>
                    </div>
                `;
            }
            
            modalBody.innerHTML = html;
        }

        function renderDeepExploreError(message) {
            const modalBody = document.getElementById('modalBody');
            modalBody.innerHTML = `
                <div class="error-container">
                    <div class="error-icon">⚠️</div>
                    <div class="error-message">${message}</div>
                </div>
            `;
        }
    </script>
</body>
</html>
"""

    CATEGORY_NAV_LINK_TEMPLATE = '<a href="#{{category_id}}" class="nav-link">{{category_name}}</a>'

    CATEGORY_SECTION_TEMPLATE = """
        <div class="category-section" id="{{category_id}}">
            <div class="category-header">
                <span class="category-badge">{{category_name}}</span>
                <span class="category-count">{{article_count}} 篇文章</span>
            </div>
            <div class="articles-grid">
                {{article_cards}}
            </div>
        </div>
    """

    ARTICLE_CARD_TEMPLATE = """
        <div class="article-card">
            <div class="article-title">
                <a href="{{url}}" target="_blank" title="点击打开原文">
                    {{title}}
                </a>
            </div>
            <div class="article-meta">
                <span class="meta-badge">🕐 {{publish_time}}</span>
                <span class="meta-badge confidence-{{confidence_level}}">
                    🎯 置信度: {{confidence}}
                </span>
            </div>
            {{preview_content}}
            <div class="article-actions">
                <button class="deep-explore-btn" data-url="{{url}}" data-title="{{title}}">
                    🔍 深度探索
                </button>
            </div>
        </div>
    """

    SUMMARY_NAV_LINK = '<a href="#summary" class="nav-link" style="background: linear-gradient(135deg, #e91e63, #9c27b0); color: #fff; border-color: #e91e63;">📋 新闻简报</a>'

    SUMMARY_SECTION_TEMPLATE = """
        <div class="summary-section" id="summary">
            <div class="summary-header">
                <span class="summary-badge">📋 新闻简报</span>
            </div>
            <div class="summary-content">
                {{summary_content}}
            </div>
        </div>
    """

    SUMMARY_EMPTY_TEMPLATE = """
        <div class="summary-section" id="summary">
            <div class="summary-header">
                <span class="summary-badge">📋 新闻简报</span>
            </div>
            <div class="summary-empty">
                暂无新闻简报（API调用失败或未配置API密钥）
            </div>
        </div>
    """

    @staticmethod
    def _generate_category_id(category_name):
        """生成分类的ID（用于锚点）"""
        return "category-" + quote(category_name, safe="")

    @staticmethod
    def _get_confidence_level(confidence):
        """根据置信度返回级别"""
        if confidence >= 0.8:
            return "high"
        elif confidence >= 0.5:
            return "medium"
        else:
            return "low"

    @staticmethod
    def _escape_html(text):
        """转义HTML特殊字符"""
        if not text:
            return ""
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#039;")
        )

    @staticmethod
    def _render_template(template, **kwargs):
        """使用 {{variable}} 语法渲染模板"""
        result = template
        for key, value in kwargs.items():
            result = result.replace("{{" + key + "}}", str(value))
        return result

    @classmethod
    def generate_html(cls, articles, output_path=None, website_name="未知网站", website_url="", website_description="自动抓取与智能分类", news_summary=None):
        """
        生成HTML文件

        Args:
            articles: 文章列表
            output_path: 输出文件路径，如果为None则返回HTML字符串
            website_name: 网站名称
            website_url: 网站URL
            website_description: 网站描述
            news_summary: 新闻简报文本

        Returns:
            如果output_path为None，返回HTML字符串；否则返回文件路径
        """
        if not articles:
            articles = []

        articles_by_category = {}
        for article in articles:
            category = article.get("category", "未分类")
            if category not in articles_by_category:
                articles_by_category[category] = []
            articles_by_category[category].append(article)

        sorted_categories = sorted(articles_by_category.keys())

        category_nav_links = []
        for idx, category in enumerate(sorted_categories):
            category_id = f"category-{idx}"
            category_nav_links.append(
                cls._render_template(
                    cls.CATEGORY_NAV_LINK_TEMPLATE,
                    category_id=category_id,
                    category_name=cls._escape_html(category)
                )
            )
        category_nav_links.append(cls.SUMMARY_NAV_LINK)
        category_nav_links_html = "\n".join(category_nav_links)

        if news_summary:
            summary_section = cls._render_template(
                cls.SUMMARY_SECTION_TEMPLATE,
                summary_content=cls._escape_html(news_summary).replace("\n", "<br>")
            )
        else:
            summary_section = cls.SUMMARY_EMPTY_TEMPLATE

        category_sections = []
        for idx, category in enumerate(sorted_categories):
            category_id = f"category-{idx}"
            category_articles = articles_by_category[category]

            article_cards = []
            for article in category_articles:
                original_title = article.get("title", "无标题")
                title = cls._escape_html(original_title)
                url = cls._escape_html(article.get("url", "#"))
                publish_time = article.get("publish_time", "未知")
                confidence = article.get("confidence", 0.0)
                confidence_percent = f"{confidence:.1%}"
                confidence_level = cls._get_confidence_level(confidence)

                preview_html = ""
                cleaned_content = article.get("cleaned_content", "")
                if cleaned_content:
                    preview = cleaned_content[:150]
                    if len(cleaned_content) > 150:
                        preview += "..."
                    preview_html = f'<div class="article-preview">{cls._escape_html(preview)}</div>'

                article_card = cls._render_template(
                    cls.ARTICLE_CARD_TEMPLATE,
                    title=title,
                    url=url,
                    publish_time=publish_time,
                    confidence=confidence_percent,
                    confidence_level=confidence_level,
                    preview_content=preview_html
                )
                article_cards.append(article_card)

            category_section = cls._render_template(
                cls.CATEGORY_SECTION_TEMPLATE,
                category_id=category_id,
                category_name=cls._escape_html(category),
                article_count=len(category_articles),
                article_cards="\n".join(article_cards)
            )
            category_sections.append(category_section)

        category_sections_html = "\n".join(category_sections)

        generate_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        total_count = len(articles)
        category_count = len(sorted_categories)

        html = cls._render_template(
            cls.HTML_TEMPLATE,
            website_name=cls._escape_html(website_name),
            website_url=cls._escape_html(website_url),
            website_description=cls._escape_html(website_description),
            generate_time=generate_time,
            total_count=total_count,
            category_count=category_count,
            category_nav_links=category_nav_links_html,
            summary_section=summary_section,
            category_sections=category_sections_html
        )

        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html)
            return output_path
        else:
            return html

    @classmethod
    def open_in_browser(cls, file_path):
        """在浏览器中打开HTML文件"""
        import webbrowser
        absolute_path = os.path.abspath(file_path)
        file_url = "file://" + absolute_path.replace("\\", "/")
        webbrowser.open(file_url)
        return file_url
