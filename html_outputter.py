import os
from datetime import datetime
from urllib.parse import quote


class HTMLOutputter:
    """HTML输出器"""

    HTML_TEMPLATE = '''<!DOCTYPE html>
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
            font-family: inherit;
        }

        .deep-explore-btn:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        }

        .deep-explore-btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }

        .deep-explore-btn .spinner {
            width: 14px;
            height: 14px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            border-top-color: #fff;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        }

        @keyframes spin {
            to {
                transform: rotate(360deg);
            }
        }

        .modal-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.6);
            display: none;
            justify-content: center;
            align-items: center;
            z-index: 10000;
            padding: 20px;
        }

        .modal-overlay.visible {
            display: flex;
        }

        .modal-container {
            max-width: 1000px;
            width: 100%;
            max-height: 90vh;
            background: #fff;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            animation: modalIn 0.3s ease;
        }

        @keyframes modalIn {
            from {
                opacity: 0;
                transform: scale(0.95) translateY(20px);
            }
            to {
                opacity: 1;
                transform: scale(1) translateY(0);
            }
        }

        .modal-header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #fff;
            padding: 20px 30px;
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 15px;
        }

        .modal-header-content {
            flex: 1;
        }

        .modal-header h2 {
            font-size: 1.3rem;
            margin-bottom: 8px;
            font-weight: 600;
        }

        .modal-subtitle {
            font-size: 0.9rem;
            opacity: 0.8;
            word-break: break-word;
        }

        .modal-close-btn {
            background: rgba(255, 255, 255, 0.1);
            border: none;
            color: #fff;
            width: 36px;
            height: 36px;
            border-radius: 50%;
            font-size: 1.2rem;
            cursor: pointer;
            transition: all 0.3s ease;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .modal-close-btn:hover {
            background: rgba(255, 255, 255, 0.2);
        }

        .modal-body {
            flex: 1;
            overflow-y: auto;
            padding: 30px;
        }

        .modal-loading {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 60px 20px;
            color: #6c757d;
        }

        .modal-loading .spinner {
            width: 48px;
            height: 48px;
            border: 3px solid rgba(102, 126, 234, 0.2);
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-bottom: 20px;
        }

        .modal-loading-text {
            font-size: 1rem;
        }

        .modal-loading-subtitle {
            font-size: 0.85rem;
            margin-top: 8px;
            opacity: 0.7;
        }

        .modal-section {
            margin-bottom: 30px;
        }

        .modal-section-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }

        .modal-section-title {
            font-size: 1.1rem;
            font-weight: 600;
            color: #1a1a2e;
        }

        .modal-section-count {
            background: #e9ecef;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 0.8rem;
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
            margin-bottom: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 10px;
            border-left: 3px solid #667eea;
            transition: all 0.3s ease;
        }

        .timeline-item:hover {
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
            transform: translateX(5px);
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
            font-size: 1rem;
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
            padding: 25px;
            border-left: 4px solid #e91e63;
        }

        .summary-label {
            font-size: 1rem;
            font-weight: 600;
            color: #e91e63;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 8px;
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

        .empty-state {
            text-align: center;
            padding: 40px;
            color: #6c757d;
            background: #f8f9fa;
            border-radius: 10px;
            border: 2px dashed #dee2e6;
        }

        .empty-state .empty-icon {
            font-size: 3rem;
            margin-bottom: 15px;
        }

        .empty-state .empty-text {
            font-size: 1rem;
            line-height: 1.6;
        }

        .error-state {
            text-align: center;
            padding: 40px;
            color: #721c24;
            background: #f8d7da;
            border-radius: 10px;
            border: 1px solid #f5c6cb;
        }

        .error-state .error-icon {
            font-size: 3rem;
            margin-bottom: 15px;
        }

        .error-state .error-text {
            font-size: 1rem;
            line-height: 1.6;
        }

        .error-state .error-details {
            font-size: 0.85rem;
            margin-top: 10px;
            opacity: 0.8;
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

        .interested-category {
            margin-bottom: 50px;
            padding: 20px;
            background: linear-gradient(135deg, #fff5f5 0%, #fff0f6 100%);
            border-radius: 16px;
            border: 2px solid #ff6b6b;
        }

        .interested-badge {
            background: linear-gradient(135deg, #ff6b6b 0%, #feca57 100%) !important;
            box-shadow: 0 4px 15px rgba(255, 107, 107, 0.4);
        }

        .interested-count {
            background: linear-gradient(135deg, #ff6b6b 0%, #feca57 100%) !important;
            color: #fff !important;
            font-weight: 600;
        }

        .interested-category .article-preview {
            -webkit-line-clamp: 6 !important;
            color: #333 !important;
        }

        .interested-category .article-card {
            background: #fff;
            border: 1px solid #ffcccc;
        }

        .interested-category .article-card::before {
            background: linear-gradient(180deg, #ff6b6b 0%, #feca57 100%) !important;
        }

        .interested-category .article-title a {
            color: #c0392b;
            font-weight: 700;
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

            .modal-container {
                max-height: 95vh;
            }

            .modal-header {
                padding: 15px 20px;
            }

            .modal-header h2 {
                font-size: 1.1rem;
            }

            .modal-body {
                padding: 20px;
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
                <div class="modal-header-content">
                    <h2 id="modalTitle">🔍 深度探索 - 发展脉络分析</h2>
                    <div class="modal-subtitle" id="modalSubtitle"></div>
                </div>
                <button class="modal-close-btn" id="modalCloseBtn" title="关闭">×</button>
            </div>
            <div class="modal-body" id="modalBody">
                <div class="modal-loading" id="modalLoading">
                    <div class="spinner"></div>
                    <div class="modal-loading-text">正在进行深度探索分析...</div>
                    <div class="modal-loading-subtitle">请稍候，AI正在分析相关新闻并生成发展脉络</div>
                </div>
            </div>
        </div>
    </div>

    <script>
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

        var currentDeepExploreBtn = null;
        var currentArticleTitle = '';
        var currentArticleUrl = '';

        function getApiBaseUrl() {
            if (window.location.protocol === 'file:') {
                return null;
            }
            var path = window.location.pathname;
            if (path && path.includes('/report/')) {
                return '..';
            }
            return '';
        }

        function openDeepExploreModal(articleTitle, articleUrl, btn) {
            currentDeepExploreBtn = btn;
            currentArticleTitle = articleTitle;
            currentArticleUrl = articleUrl;

            var modal = document.getElementById('deepExploreModal');
            var modalBody = document.getElementById('modalBody');
            var modalSubtitle = document.getElementById('modalSubtitle');

            modalSubtitle.textContent = articleTitle;

            modalBody.innerHTML = `
                <div class="modal-loading" id="modalLoading">
                    <div class="spinner"></div>
                    <div class="modal-loading-text">正在进行深度探索分析...</div>
                    <div class="modal-loading-subtitle">请稍候，AI正在分析相关新闻并生成发展脉络</div>
                </div>
            `;

            modal.classList.add('visible');
            document.body.style.overflow = 'hidden';

            btn.disabled = true;
            btn.innerHTML = '<span class="spinner"></span><span>分析中...</span>';

            fetchDeepExploreData(articleTitle, articleUrl);
        }

        function fetchDeepExploreData(articleTitle, articleUrl) {
            var apiBase = getApiBaseUrl();
            
            if (apiBase === null) {
                showDeepExploreError('需要通过 Web 服务器访问', '请先启动程序，在浏览器中访问 http://localhost:5000，运行爬虫任务后点击"查看详细报告"链接。');
                return;
            }

            var apiUrl = (apiBase ? apiBase + '/' : '') + 'api/deep-explore';

            fetch(apiUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    article_title: articleTitle,
                    article_url: articleUrl
                })
            })
            .then(function(response) {
                return response.json();
            })
            .then(function(data) {
                if (data.success) {
                    renderDeepExploreResult(data);
                } else {
                    showDeepExploreError('深度探索失败', data.message || '未知错误');
                }
            })
            .catch(function(error) {
                showDeepExploreError('网络请求失败', error.message);
            })
            .finally(function() {
                if (currentDeepExploreBtn) {
                    currentDeepExploreBtn.disabled = false;
                    currentDeepExploreBtn.innerHTML = '🔍 深度探索';
                }
            });
        }

        function renderDeepExploreResult(data) {
            var modalBody = document.getElementById('modalBody');
            var relatedArticles = data.related_articles || [];
            var summary = data.summary;

            var html = '';

            if (relatedArticles.length > 0) {
                html += `
                    <div class="modal-section">
                        <div class="modal-section-header">
                            <span class="modal-section-title">📰 近五天相关新闻</span>
                            <span class="modal-section-count">` + relatedArticles.length + ` 篇</span>
                        </div>
                        <div class="timeline-items">
                `;

                var sortedArticles = relatedArticles.slice().sort(function(a, b) {
                    var dateA = a.publish_time || '';
                    var dateB = b.publish_time || '';
                    return dateB.localeCompare(dateA);
                });

                for (var i = 0; i < sortedArticles.length; i++) {
                    var article = sortedArticles[i];
                    var title = article.title || '无标题';
                    var url = article.url || '#';
                    var publishTime = article.publish_time || '未知时间';
                    var preview = article.preview || '';

                    html += `
                        <div class="timeline-item">
                            <div class="timeline-date">` + escapeHtml(publishTime) + `</div>
                            <div class="timeline-title-item">
                                <a href="` + escapeHtml(url) + `" target="_blank">` + escapeHtml(title) + `</a>
                            </div>
                    `;

                    if (preview) {
                        html += '<div class="timeline-preview">' + escapeHtml(preview) + '</div>';
                    }

                    html += '</div>';
                }

                html += `
                        </div>
                    </div>
                `;
            } else {
                html += `
                    <div class="modal-section">
                        <div class="modal-section-header">
                            <span class="modal-section-title">📰 近五天相关新闻</span>
                        </div>
                        <div class="empty-state">
                            <div class="empty-icon">😔</div>
                            <div class="empty-text">
                                未找到相关的历史新闻报道<br>
                                <small>系统将基于当前文章标题进行推测性分析</small>
                            </div>
                        </div>
                    </div>
                `;
            }

            if (summary) {
                html += `
                    <div class="modal-section">
                        <div class="modal-section-header">
                            <span class="modal-section-title">🤖 AI发展脉络分析</span>
                        </div>
                        <div class="summary-container">
                            <div class="summary-label">📋 分析结果</div>
                            <div class="summary-content">` + escapeHtml(summary) + `</div>
                        </div>
                    </div>
                `;
            } else {
                html += `
                    <div class="modal-section">
                        <div class="modal-section-header">
                            <span class="modal-section-title">🤖 AI发展脉络分析</span>
                        </div>
                        <div class="empty-state">
                            <div class="empty-icon">⚠️</div>
                            <div class="empty-text">
                                未能生成发展脉络分析<br>
                                <small>请检查 API 配置是否正确</small>
                            </div>
                        </div>
                    </div>
                `;
            }

            modalBody.innerHTML = html;
        }

        function showDeepExploreError(title, message) {
            var modalBody = document.getElementById('modalBody');

            modalBody.innerHTML = `
                <div class="error-state">
                    <div class="error-icon">⚠️</div>
                    <div class="error-text">` + escapeHtml(title) + `</div>
                    <div class="error-details">` + escapeHtml(message) + `</div>
                </div>
            `;
        }

        function closeDeepExploreModal() {
            var modal = document.getElementById('deepExploreModal');
            modal.classList.remove('visible');
            document.body.style.overflow = '';

            if (currentDeepExploreBtn) {
                currentDeepExploreBtn.disabled = false;
                currentDeepExploreBtn.innerHTML = '🔍 深度探索';
            }
        }

        function escapeHtml(text) {
            if (!text) return '';
            var div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        document.getElementById('modalCloseBtn').addEventListener('click', closeDeepExploreModal);

        document.getElementById('deepExploreModal').addEventListener('click', function(e) {
            if (e.target === this) {
                closeDeepExploreModal();
            }
        });

        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                closeDeepExploreModal();
            }
        });

        function initDeepExploreButtons() {
            var isFileProtocol = window.location.protocol === 'file:';
            var deepExploreBtns = document.querySelectorAll('.deep-explore-btn');
            
            deepExploreBtns.forEach(function(btn) {
                if (isFileProtocol) {
                    btn.style.opacity = '0.6';
                    btn.title = '需要通过 Web 服务器访问此功能';
                    btn.addEventListener('click', function(e) {
                        e.preventDefault();
                        alert('⚠️ 深度探索功能需要通过 Web 服务器访问！\\n\\n请先启动程序，然后在浏览器中访问 http://localhost:5000，\\n运行爬虫任务后点击"查看详细报告"链接。');
                    });
                } else {
                    btn.addEventListener('click', function(e) {
                        e.preventDefault();
                        var articleTitle = btn.getAttribute('data-title');
                        var articleUrl = btn.getAttribute('data-url');
                        if (articleTitle) {
                            openDeepExploreModal(articleTitle, articleUrl, btn);
                        }
                    });
                }
            });
        }

        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', initDeepExploreButtons);
        } else {
            initDeepExploreButtons();
        }
    </script>
</body>
</html>
'''

    CATEGORY_NAV_LINK_TEMPLATE = '<a href="#{{category_id}}" class="nav-link">{{category_name}}</a>'
    CATEGORY_NAV_LINK_INTERESTED_TEMPLATE = '<a href="#{{category_id}}" class="nav-link" style="background: linear-gradient(135deg, #ff6b6b, #feca57); color: #fff; border-color: #ff6b6b; font-weight: 600;">⭐ {{category_name}}</a>'

    CATEGORY_SECTION_TEMPLATE = '''
        <div class="category-section" id="{{category_id}}">
            <div class="category-header">
                <span class="category-badge">{{category_name}}</span>
                <span class="category-count">{{article_count}} 篇文章</span>
            </div>
            <div class="articles-grid">
                {{article_cards}}
            </div>
        </div>
    '''

    CATEGORY_SECTION_INTERESTED_TEMPLATE = '''
        <div class="category-section interested-category" id="{{category_id}}">
            <div class="category-header">
                <span class="category-badge interested-badge">⭐ {{category_name}}</span>
                <span class="category-count interested-count">{{article_count}} 篇文章 (您感兴趣的领域)</span>
            </div>
            <div class="articles-grid">
                {{article_cards}}
            </div>
        </div>
    '''

    ARTICLE_CARD_TEMPLATE = '''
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
                <button class="deep-explore-btn" data-title="{{data_title}}" data-url="{{data_url}}">
                    🔍 深度探索
                </button>
            </div>
        </div>
    '''

    SUMMARY_NAV_LINK = '<a href="#summary" class="nav-link" style="background: linear-gradient(135deg, #e91e63, #9c27b0); color: #fff; border-color: #e91e63;">📋 新闻简报</a>'

    SUMMARY_SECTION_TEMPLATE = '''
        <div class="summary-section" id="summary">
            <div class="summary-header">
                <span class="summary-badge">📋 新闻简报</span>
            </div>
            <div class="summary-content">
                {{summary_content}}
            </div>
        </div>
    '''

    SUMMARY_EMPTY_TEMPLATE = '''
        <div class="summary-section" id="summary">
            <div class="summary-header">
                <span class="summary-badge">📋 新闻简报</span>
            </div>
            <div class="summary-empty">
                暂无新闻简报（API调用失败或未配置API密钥）
            </div>
        </div>
    '''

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
    def generate_html(cls, articles, output_path=None, website_name="未知网站", website_url="", website_description="自动抓取与智能分类", news_summary=None, interested_categories: list = None):
        """
        生成HTML文件

        Args:
            articles: 文章列表
            output_path: 输出文件路径，如果为None则返回HTML字符串
            website_name: 网站名称
            website_url: 网站URL
            website_description: 网站描述
            news_summary: 新闻简报文本
            interested_categories: 用户感兴趣的领域列表

        Returns:
            如果output_path为None，返回HTML字符串；否则返回文件路径
        """
        if not articles:
            articles = []
        
        if interested_categories is None:
            interested_categories = []

        articles_by_category = {}
        for article in articles:
            category = article.get("category", "未分类")
            if category not in articles_by_category:
                articles_by_category[category] = []
            articles_by_category[category].append(article)

        interested_set = set(interested_categories)
        interested_categories_present = [cat for cat in interested_categories if cat in articles_by_category]
        other_categories = [cat for cat in sorted(articles_by_category.keys()) if cat not in interested_set]
        sorted_categories = interested_categories_present + other_categories

        category_nav_links = []
        for idx, category in enumerate(sorted_categories):
            category_id = f"category-{idx}"
            is_interested = category in interested_set
            
            if is_interested:
                category_nav_links.append(
                    cls._render_template(
                        cls.CATEGORY_NAV_LINK_INTERESTED_TEMPLATE,
                        category_id=category_id,
                        category_name=cls._escape_html(category)
                    )
                )
            else:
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
            is_interested = category in interested_set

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
                    if is_interested:
                        preview = cleaned_content[:300]
                        if len(cleaned_content) > 300:
                            preview += "..."
                    else:
                        preview = cleaned_content[:100]
                        if len(cleaned_content) > 100:
                            preview += "..."
                    preview_html = f'<div class="article-preview">{cls._escape_html(preview)}</div>'

                article_card = cls._render_template(
                    cls.ARTICLE_CARD_TEMPLATE,
                    title=title,
                    url=url,
                    publish_time=publish_time,
                    confidence=confidence_percent,
                    confidence_level=confidence_level,
                    preview_content=preview_html,
                    data_title=cls._escape_html(original_title),
                    data_url=cls._escape_html(article.get("url", ""))
                )
                article_cards.append(article_card)

            if is_interested:
                category_section = cls._render_template(
                    cls.CATEGORY_SECTION_INTERESTED_TEMPLATE,
                    category_id=category_id,
                    category_name=cls._escape_html(category),
                    article_count=len(category_articles),
                    article_cards="\n".join(article_cards)
                )
            else:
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
