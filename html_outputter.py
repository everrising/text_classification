import json
import os
from typing import List, Dict, Optional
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

        .cloud-section {
            margin-bottom: 50px;
        }

        .cloud-header {
            display: flex;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #e91e63;
        }

        .cloud-badge {
            background: linear-gradient(135deg, #e91e63 0%, #9c27b0 100%);
            color: #fff;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 1.1rem;
            font-weight: 600;
            margin-right: 15px;
        }

        .cloud-stats {
            background: #f8f9fa;
            padding: 4px 12px;
            border-radius: 15px;
            font-size: 0.85rem;
            color: #495057;
        }

        .cloud-container {
            position: relative;
            width: 100%;
            height: 600px;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            border-radius: 12px;
            overflow: hidden;
            border: 2px solid #667eea;
        }

        .cloud-canvas {
            width: 100%;
            height: 100%;
        }

        .cloud-tooltip {
            position: absolute;
            background: rgba(0, 0, 0, 0.9);
            color: #fff;
            padding: 12px 16px;
            border-radius: 8px;
            font-size: 0.85rem;
            pointer-events: none;
            z-index: 1000;
            max-width: 300px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
            display: none;
        }

        .cloud-tooltip.visible {
            display: block;
        }

        .cloud-tooltip-title {
            font-weight: 600;
            margin-bottom: 8px;
            color: #667eea;
        }

        .cloud-tooltip-category {
            font-size: 0.8rem;
            margin-bottom: 6px;
            color: #aaa;
        }

        .cloud-tooltip-content {
            font-size: 0.8rem;
            color: #ddd;
            line-height: 1.5;
        }

        .cloud-legend {
            position: absolute;
            top: 15px;
            right: 15px;
            background: rgba(0, 0, 0, 0.8);
            padding: 15px;
            border-radius: 8px;
            color: #fff;
            font-size: 0.8rem;
        }

        .cloud-legend-title {
            font-weight: 600;
            margin-bottom: 10px;
            color: #667eea;
        }

        .cloud-legend-item {
            display: flex;
            align-items: center;
            margin-bottom: 6px;
        }

        .cloud-legend-color {
            width: 16px;
            height: 16px;
            border-radius: 50%;
            margin-right: 8px;
        }

        .cloud-legend-label {
            color: #ddd;
        }

        .cloud-controls {
            display: flex;
            gap: 10px;
            margin-top: 15px;
            flex-wrap: wrap;
        }

        .cloud-control-btn {
            padding: 8px 16px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            border: none;
            border-radius: 20px;
            font-size: 0.85rem;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .cloud-control-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        }

        .cloud-analysis-section {
            margin-top: 30px;
        }

        .cloud-analysis-header {
            display: flex;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #2ecc71;
        }

        .cloud-analysis-badge {
            background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
            color: #fff;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 1.1rem;
            font-weight: 600;
            margin-right: 15px;
        }

        .cloud-analysis-container {
            background: linear-gradient(135deg, #f0fff4 0%, #e8f5e9 100%);
            border-radius: 12px;
            padding: 25px;
            border-left: 4px solid #2ecc71;
        }

        .cloud-analysis-content {
            font-size: 0.95rem;
            line-height: 1.8;
            color: #333;
            white-space: pre-wrap;
            background: rgba(255, 255, 255, 0.8);
            padding: 20px;
            border-radius: 8px;
        }

        .cloud-insights {
            margin-top: 20px;
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 15px;
        }

        .cloud-insight-card {
            background: #fff;
            border: 1px solid #e9ecef;
            border-radius: 10px;
            padding: 15px;
            border-left: 3px solid #2ecc71;
        }

        .cloud-insight-title {
            font-weight: 600;
            margin-bottom: 8px;
            color: #27ae60;
        }

        .cloud-insight-content {
            font-size: 0.85rem;
            color: #6c757d;
            line-height: 1.5;
        }

        .cloud-loading {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            color: #fff;
        }

        .cloud-loading .spinner {
            width: 48px;
            height: 48px;
            border: 3px solid rgba(102, 126, 234, 0.2);
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }

        .cloud-empty {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            color: #aaa;
        }

        .cloud-empty-icon {
            font-size: 3rem;
            margin-bottom: 15px;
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

        var cloudCanvas = null;
        var cloudCtx = null;
        var cloudNodes = [];
        var cloudEdges = [];
        var cloudAnimationId = null;
        var isCloudAnimating = true;
        var hoveredNode = null;

        function initCorrelationCloud() {
            if (typeof cloudData === 'undefined' || !cloudData) {
                return;
            }

            cloudCanvas = document.getElementById('cloudCanvas');
            if (!cloudCanvas) {
                return;
            }

            cloudCtx = cloudCanvas.getContext('2d');
            
            var container = cloudCanvas.parentElement;
            cloudCanvas.width = container.clientWidth;
            cloudCanvas.height = container.clientHeight;

            cloudNodes = cloudData.nodes || [];
            cloudEdges = cloudData.edges || [];

            initCloudPhysics();

            cloudCanvas.addEventListener('mousemove', handleCloudMouseMove);
            cloudCanvas.addEventListener('click', handleCloudClick);
            cloudCanvas.addEventListener('mouseleave', function() {
                hoveredNode = null;
                hideCloudTooltip();
            });

            window.addEventListener('resize', function() {
                if (cloudCanvas) {
                    cloudCanvas.width = container.clientWidth;
                    cloudCanvas.height = container.clientHeight;
                }
            });

            startCloudAnimation();
        }

        function initCloudPhysics() {
            var centerX = cloudCanvas.width / 2;
            var centerY = cloudCanvas.height / 2;
            var angleStep = (2 * Math.PI) / (cloudNodes.length || 1);

            cloudNodes.forEach(function(node, index) {
                if (!node.x || !node.y) {
                    var angle = index * angleStep;
                    var radius = 150 + Math.random() * 100;
                    node.x = centerX + radius * Math.cos(angle);
                    node.y = centerY + radius * Math.sin(angle);
                }
                node.vx = 0;
                node.vy = 0;
                node.fixed = false;
            });
        }

        function updateCloudPhysics() {
            if (!cloudNodes.length) return;

            var centerX = cloudCanvas.width / 2;
            var centerY = cloudCanvas.height / 2;
            var damping = 0.9;
            var repulsionStrength = 500;
            var attractionStrength = 0.01;
            var centerPullStrength = 0.001;

            cloudNodes.forEach(function(node, i) {
                if (node.fixed) return;

                cloudNodes.forEach(function(other, j) {
                    if (i === j) return;
                    var dx = node.x - other.x;
                    var dy = node.y - other.y;
                    var dist = Math.sqrt(dx * dx + dy * dy) || 1;
                    var minDist = 30 + (node.size || 1) * 10 + (other.size || 1) * 10;
                    
                    if (dist < minDist) {
                        var force = repulsionStrength / (dist * dist);
                        node.vx += (dx / dist) * force;
                        node.vy += (dy / dist) * force;
                    }
                });
            });

            cloudEdges.forEach(function(edge) {
                var sourceNode = cloudNodes.find(function(n) { return n.id === edge.source; });
                var targetNode = cloudNodes.find(function(n) { return n.id === edge.target; });
                
                if (sourceNode && targetNode && !sourceNode.fixed && !targetNode.fixed) {
                    var dx = targetNode.x - sourceNode.x;
                    var dy = targetNode.y - sourceNode.y;
                    var dist = Math.sqrt(dx * dx + dy * dy) || 1;
                    var idealDist = 100 + (1 - edge.weight) * 100;
                    
                    if (dist > idealDist) {
                        var force = (dist - idealDist) * attractionStrength * edge.weight;
                        sourceNode.vx += (dx / dist) * force;
                        sourceNode.vy += (dy / dist) * force;
                        targetNode.vx -= (dx / dist) * force;
                        targetNode.vy -= (dy / dist) * force;
                    }
                }
            });

            cloudNodes.forEach(function(node) {
                if (node.fixed) return;
                
                node.vx += (centerX - node.x) * centerPullStrength;
                node.vy += (centerY - node.y) * centerPullStrength;
                
                node.vx *= damping;
                node.vy *= damping;
                
                node.x += node.vx;
                node.y += node.vy;
                
                var margin = 50;
                node.x = Math.max(margin, Math.min(cloudCanvas.width - margin, node.x));
                node.y = Math.max(margin, Math.min(cloudCanvas.height - margin, node.y));
            });
        }

        function drawCloud() {
            if (!cloudCtx || !cloudNodes.length) return;

            cloudCtx.clearRect(0, 0, cloudCanvas.width, cloudCanvas.height);

            cloudEdges.forEach(function(edge) {
                var sourceNode = cloudNodes.find(function(n) { return n.id === edge.source; });
                var targetNode = cloudNodes.find(function(n) { return n.id === edge.target; });
                
                if (sourceNode && targetNode) {
                    cloudCtx.beginPath();
                    cloudCtx.moveTo(sourceNode.x, sourceNode.y);
                    cloudCtx.lineTo(targetNode.x, targetNode.y);
                    
                    var alpha = 0.2 + edge.weight * 0.6;
                    cloudCtx.strokeStyle = 'rgba(102, 126, 234, ' + alpha + ')';
                    cloudCtx.lineWidth = 1 + edge.weight * 4;
                    cloudCtx.stroke();
                }
            });

            cloudNodes.forEach(function(node) {
                var radius = 10 + (node.size || 1) * 5;
                var color = categoryColors[node.category] || '#95a5a6';
                
                var isHovered = hoveredNode && hoveredNode.id === node.id;
                
                cloudCtx.beginPath();
                cloudCtx.arc(node.x, node.y, radius, 0, 2 * Math.PI);
                
                var gradient = cloudCtx.createRadialGradient(
                    node.x - radius * 0.3, node.y - radius * 0.3, 0,
                    node.x, node.y, radius
                );
                gradient.addColorStop(0, isHovered ? '#fff' : lightenColor(color, 30));
                gradient.addColorStop(1, color);
                
                cloudCtx.fillStyle = gradient;
                cloudCtx.fill();
                
                if (isHovered) {
                    cloudCtx.strokeStyle = '#fff';
                    cloudCtx.lineWidth = 3;
                    cloudCtx.stroke();
                }
                
                cloudCtx.fillStyle = '#fff';
                cloudCtx.font = 'bold 11px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
                cloudCtx.textAlign = 'center';
                cloudCtx.textBaseline = 'middle';
                
                var title = node.title || '';
                var displayTitle = title.length > 8 ? title.substring(0, 8) + '...' : title;
                cloudCtx.fillText(displayTitle, node.x, node.y);
            });
        }

        function lightenColor(color, percent) {
            var num = parseInt(color.replace('#', ''), 16);
            var amt = Math.round(2.55 * percent);
            var R = (num >> 16) + amt;
            var G = (num >> 8 & 0x00FF) + amt;
            var B = (num & 0x0000FF) + amt;
            return '#' + (0x1000000 + 
                (R < 255 ? R < 1 ? 0 : R : 255) * 0x10000 + 
                (G < 255 ? G < 1 ? 0 : G : 255) * 0x100 + 
                (B < 255 ? B < 1 ? 0 : B : 255)
            ).toString(16).slice(1);
        }

        function handleCloudMouseMove(e) {
            var rect = cloudCanvas.getBoundingClientRect();
            var mouseX = e.clientX - rect.left;
            var mouseY = e.clientY - rect.top;

            hoveredNode = null;
            
            for (var i = cloudNodes.length - 1; i >= 0; i--) {
                var node = cloudNodes[i];
                var radius = 10 + (node.size || 1) * 5;
                var dx = mouseX - node.x;
                var dy = mouseY - node.y;
                var dist = Math.sqrt(dx * dx + dy * dy);
                
                if (dist <= radius) {
                    hoveredNode = node;
                    showCloudTooltip(node, e.clientX, e.clientY);
                    cloudCanvas.style.cursor = 'pointer';
                    return;
                }
            }
            
            cloudCanvas.style.cursor = 'default';
            hideCloudTooltip();
        }

        function handleCloudClick(e) {
            if (!hoveredNode) return;

            var url = hoveredNode.url;
            if (url && url !== '#') {
                window.open(url, '_blank');
            }
        }

        function showCloudTooltip(node, x, y) {
            var tooltip = document.getElementById('cloudTooltip');
            if (!tooltip) return;

            document.getElementById('tooltipTitle').textContent = node.title || '无标题';
            document.getElementById('tooltipCategory').textContent = '分类: ' + (node.category || '未分类');
            document.getElementById('tooltipContent').textContent = 
                (node.content_preview || '点击查看原文').substring(0, 100) + '...';

            tooltip.style.left = (x + 15) + 'px';
            tooltip.style.top = (y + 15) + 'px';
            tooltip.classList.add('visible');
        }

        function hideCloudTooltip() {
            var tooltip = document.getElementById('cloudTooltip');
            if (tooltip) {
                tooltip.classList.remove('visible');
            }
        }

        function startCloudAnimation() {
            isCloudAnimating = true;
            animateCloud();
        }

        function stopCloudAnimation() {
            isCloudAnimating = false;
            if (cloudAnimationId) {
                cancelAnimationFrame(cloudAnimationId);
                cloudAnimationId = null;
            }
        }

        function toggleCloudAnimation() {
            if (isCloudAnimating) {
                stopCloudAnimation();
            } else {
                startCloudAnimation();
            }
        }

        function resetCloudView() {
            initCloudPhysics();
        }

        function animateCloud() {
            if (!isCloudAnimating) return;

            updateCloudPhysics();
            drawCloud();

            cloudAnimationId = requestAnimationFrame(animateCloud);
        }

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

        function initAll() {
            initDeepExploreButtons();
            
            if (typeof cloudData !== 'undefined' && cloudData) {
                initCorrelationCloud();
            }
        }

        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', initAll);
        } else {
            initAll();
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
    CORRELATION_CLOUD_NAV_LINK = '<a href="#correlation-cloud" class="nav-link" style="background: linear-gradient(135deg, #e91e63, #9c27b0); color: #fff; border-color: #e91e63;">🌐 相关性云图</a>'

    CORRELATION_CLOUD_SECTION_TEMPLATE = '''
        <div class="cloud-section" id="correlation-cloud">
            <div class="cloud-header">
                <span class="cloud-badge">🌐 相关性云图</span>
                <span class="cloud-stats">{{node_count}} 篇文章 · {{edge_count}} 条关联</span>
            </div>
            <div class="cloud-container">
                <canvas class="cloud-canvas" id="cloudCanvas"></canvas>
                <div class="cloud-tooltip" id="cloudTooltip">
                    <div class="cloud-tooltip-title" id="tooltipTitle"></div>
                    <div class="cloud-tooltip-category" id="tooltipCategory"></div>
                    <div class="cloud-tooltip-content" id="tooltipContent"></div>
                </div>
                <div class="cloud-legend" id="cloudLegend">
                    <div class="cloud-legend-title">领域图例</div>
                    {{legend_items}}
                </div>
                <div class="cloud-loading" id="cloudLoading" style="display:none;">
                    <div class="spinner"></div>
                    <div>云图加载中...</div>
                </div>
                <div class="cloud-empty" id="cloudEmpty" style="display:none;">
                    <div class="cloud-empty-icon">📊</div>
                    <div>暂无云图数据</div>
                </div>
            </div>
            <div class="cloud-controls">
                <button class="cloud-control-btn" onclick="resetCloudView()">🔄 重置视图</button>
                <button class="cloud-control-btn" onclick="toggleCloudAnimation()">▶️ 切换动画</button>
            </div>
        </div>
    '''

    CLOUD_ANALYSIS_SECTION_TEMPLATE = '''
        <div class="cloud-analysis-section" id="cloud-analysis">
            <div class="cloud-analysis-header">
                <span class="cloud-analysis-badge">🤖 云图深度分析</span>
            </div>
            <div class="cloud-analysis-container">
                <div class="cloud-analysis-content">{{analysis_content}}</div>
            </div>
            {{insights_section}}
        </div>
    '''

    CLOUD_INSIGHTS_SECTION_TEMPLATE = '''
        <div class="cloud-insights">
            {{insight_cards}}
        </div>
    '''

    CLOUD_INSIGHT_CARD_TEMPLATE = '''
        <div class="cloud-insight-card">
            <div class="cloud-insight-title">{{insight_title}}</div>
            <div class="cloud-insight-content">{{insight_content}}</div>
        </div>
    '''

    CLOUD_LEGEND_ITEM_TEMPLATE = '''
        <div class="cloud-legend-item">
            <div class="cloud-legend-color" style="background: {{color}};"></div>
            <div class="cloud-legend-label">{{category}}</div>
        </div>
    '''

    STANDALONE_CLOUD_PAGE_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>相关性云图 - {{website_name}}</title>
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
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: #fff;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #fff;
            padding: 20px 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .header h1 {
            font-size: 1.5rem;
            font-weight: 600;
        }

        .header .back-btn {
            padding: 10px 20px;
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.3);
            border-radius: 20px;
            color: #fff;
            text-decoration: none;
            font-size: 0.9rem;
            transition: all 0.3s ease;
            cursor: pointer;
        }

        .header .back-btn:hover {
            background: rgba(255, 255, 255, 0.2);
        }

        .cloud-container {
            position: relative;
            width: 100%;
            height: 70vh;
            min-height: 500px;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        }

        .cloud-canvas {
            width: 100%;
            height: 100%;
            cursor: grab;
        }

        .cloud-canvas:active {
            cursor: grabbing;
        }

        .cloud-tooltip {
            position: absolute;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 8px;
            padding: 12px 16px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
            pointer-events: none;
            opacity: 0;
            transition: opacity 0.2s ease;
            z-index: 1000;
            max-width: 300px;
        }

        .cloud-tooltip.visible {
            opacity: 1;
        }

        .cloud-tooltip-title {
            font-weight: 600;
            font-size: 0.95rem;
            color: #1a1a2e;
            margin-bottom: 6px;
        }

        .cloud-tooltip-category {
            font-size: 0.8rem;
            color: #666;
            margin-bottom: 8px;
        }

        .cloud-tooltip-content {
            font-size: 0.85rem;
            color: #555;
            line-height: 1.5;
        }

        .cloud-legend {
            position: absolute;
            top: 20px;
            right: 20px;
            background: rgba(255, 255, 255, 0.9);
            border-radius: 8px;
            padding: 16px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
            z-index: 100;
        }

        .cloud-legend-title {
            font-weight: 600;
            font-size: 0.9rem;
            margin-bottom: 12px;
            color: #1a1a2e;
        }

        .cloud-legend-item {
            display: flex;
            align-items: center;
            margin-bottom: 8px;
            font-size: 0.85rem;
            color: #555;
        }

        .cloud-legend-color {
            width: 14px;
            height: 14px;
            border-radius: 50%;
            margin-right: 8px;
        }

        .cloud-stats {
            position: absolute;
            bottom: 20px;
            left: 20px;
            background: rgba(255, 255, 255, 0.9);
            border-radius: 8px;
            padding: 12px 16px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
            z-index: 100;
            font-size: 0.85rem;
            color: #555;
        }

        .cloud-controls {
            position: absolute;
            bottom: 20px;
            right: 20px;
            display: flex;
            gap: 10px;
            z-index: 100;
        }

        .cloud-control-btn {
            padding: 10px 18px;
            background: rgba(255, 255, 255, 0.9);
            border: none;
            border-radius: 20px;
            color: #1a1a2e;
            font-size: 0.85rem;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
        }

        .cloud-control-btn:hover {
            background: #fff;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
        }

        .cloud-loading {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            color: #666;
            z-index: 50;
        }

        .spinner {
            width: 40px;
            height: 40px;
            border: 3px solid rgba(102, 126, 234, 0.2);
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        .article-detail {
            display: none;
            position: absolute;
            top: 20px;
            left: 20px;
            width: 350px;
            max-height: calc(100% - 40px);
            background: rgba(255, 255, 255, 0.98);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.2);
            z-index: 200;
            overflow-y: auto;
        }

        .article-detail.visible {
            display: block;
        }

        .article-detail-close {
            position: absolute;
            top: 15px;
            right: 15px;
            width: 30px;
            height: 30px;
            border: none;
            background: #f0f0f0;
            border-radius: 50%;
            font-size: 1.2rem;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #666;
            transition: all 0.3s ease;
        }

        .article-detail-close:hover {
            background: #e0e0e0;
            color: #333;
        }

        .article-detail-title {
            font-size: 1.1rem;
            font-weight: 600;
            color: #1a1a2e;
            margin-bottom: 12px;
            padding-right: 35px;
        }

        .article-detail-meta {
            display: flex;
            gap: 10px;
            margin-bottom: 15px;
            flex-wrap: wrap;
        }

        .article-detail-badge {
            padding: 4px 10px;
            background: #667eea;
            color: #fff;
            border-radius: 12px;
            font-size: 0.75rem;
        }

        .article-detail-content {
            font-size: 0.9rem;
            color: #555;
            line-height: 1.6;
            margin-bottom: 15px;
        }

        .article-detail-actions {
            display: flex;
            gap: 10px;
        }

        .article-detail-btn {
            padding: 10px 16px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            border: none;
            border-radius: 20px;
            font-size: 0.85rem;
            cursor: pointer;
            text-decoration: none;
            transition: all 0.3s ease;
        }

        .article-detail-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        }

        .instructions {
            position: absolute;
            top: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(255, 255, 255, 0.9);
            padding: 8px 20px;
            border-radius: 20px;
            font-size: 0.8rem;
            color: #666;
            z-index: 100;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🌐 相关性云图 - {{website_name}}</h1>
            <a href="{{report_url}}" class="back-btn">← 返回报告</a>
        </div>

        <div class="cloud-container">
            <div class="instructions">💡 点击节点查看文章详情，点击空白处关闭</div>
            <canvas class="cloud-canvas" id="cloudCanvas"></canvas>
            <div class="cloud-tooltip" id="cloudTooltip">
                <div class="cloud-tooltip-title" id="tooltipTitle"></div>
                <div class="cloud-tooltip-category" id="tooltipCategory"></div>
                <div class="cloud-tooltip-content" id="tooltipContent"></div>
            </div>
            <div class="cloud-legend" id="cloudLegend">
                <div class="cloud-legend-title">领域图例</div>
                {{legend_items}}
            </div>
            <div class="cloud-stats" id="cloudStats">
                📊 {{node_count}} 篇文章 · {{edge_count}} 条关联
            </div>
            <div class="cloud-controls">
                <button class="cloud-control-btn" onclick="resetCloudView()">🔄 重置视图</button>
                <button class="cloud-control-btn" onclick="toggleCloudAnimation()">▶️ 切换动画</button>
            </div>
            <div class="cloud-loading" id="cloudLoading" style="display:none;">
                <div class="spinner"></div>
                <div>云图加载中...</div>
            </div>
            <div class="article-detail" id="articleDetail">
                <button class="article-detail-close" onclick="closeArticleDetail()">×</button>
                <div class="article-detail-title" id="detailTitle"></div>
                <div class="article-detail-meta" id="detailMeta"></div>
                <div class="article-detail-content" id="detailContent"></div>
                <div class="article-detail-actions" id="detailActions"></div>
            </div>
        </div>
    </div>

    <script>
        var cloudData = null;
        var categoryColors = {{category_colors_json}};
        
        var cloudCanvas = null;
        var cloudCtx = null;
        var cloudNodes = [];
        var cloudEdges = [];
        var cloudAnimationId = null;
        var isCloudAnimating = true;
        var hoveredNode = null;
        
        function init() {
            cloudCanvas = document.getElementById('cloudCanvas');
            if (!cloudCanvas) {
                console.error('Canvas not found');
                return;
            }

            cloudCtx = cloudCanvas.getContext('2d');
            
            var container = cloudCanvas.parentElement;
            cloudCanvas.width = container.clientWidth;
            cloudCanvas.height = container.clientHeight;

            fetch('cloud_data.json')
                .then(function(response) {
                    return response.json();
                })
                .then(function(data) {
                    cloudData = data;
                    cloudNodes = cloudData.nodes || [];
                    cloudEdges = cloudData.edges || [];
                    
                    console.log('Cloud data loaded:', cloudNodes.length, 'nodes,', cloudEdges.length, 'edges');
                    
                    initCloudPhysics();
                    bindEvents();
                    startCloudAnimation();
                })
                .catch(function(error) {
                    console.error('Failed to load cloud data:', error);
                    document.getElementById('cloudLoading').style.display = 'block';
                    document.getElementById('cloudLoading').innerHTML = '<div class="error-icon">⚠️</div><div>加载云图数据失败</div>';
                });

            window.addEventListener('resize', function() {
                if (cloudCanvas) {
                    var container = cloudCanvas.parentElement;
                    cloudCanvas.width = container.clientWidth;
                    cloudCanvas.height = container.clientHeight;
                }
            });
        }

        function initCloudPhysics() {
            var centerX = cloudCanvas.width / 2;
            var centerY = cloudCanvas.height / 2;
            var angleStep = (2 * Math.PI) / (cloudNodes.length || 1);

            cloudNodes.forEach(function(node, index) {
                if (!node.x || !node.y) {
                    var angle = index * angleStep;
                    var radius = 150 + Math.random() * 100;
                    node.x = centerX + radius * Math.cos(angle);
                    node.y = centerY + radius * Math.sin(angle);
                }
                node.vx = 0;
                node.vy = 0;
                node.fixed = false;
            });
        }

        function updateCloudPhysics() {
            if (!cloudNodes.length) return;

            var centerX = cloudCanvas.width / 2;
            var centerY = cloudCanvas.height / 2;
            var damping = 0.9;
            var repulsionStrength = 500;
            var attractionStrength = 0.01;
            var centerPullStrength = 0.001;

            cloudNodes.forEach(function(node, i) {
                if (node.fixed) return;

                cloudNodes.forEach(function(other, j) {
                    if (i === j) return;
                    var dx = node.x - other.x;
                    var dy = node.y - other.y;
                    var dist = Math.sqrt(dx * dx + dy * dy) || 1;
                    var minDist = 30 + (node.size || 1) * 10 + (other.size || 1) * 10;
                    
                    if (dist < minDist) {
                        var force = repulsionStrength / (dist * dist);
                        node.vx += (dx / dist) * force;
                        node.vy += (dy / dist) * force;
                    }
                });
            });

            cloudEdges.forEach(function(edge) {
                var sourceNode = cloudNodes.find(function(n) { return n.id === edge.source; });
                var targetNode = cloudNodes.find(function(n) { return n.id === edge.target; });
                
                if (sourceNode && targetNode && !sourceNode.fixed && !targetNode.fixed) {
                    var dx = targetNode.x - sourceNode.x;
                    var dy = targetNode.y - sourceNode.y;
                    var dist = Math.sqrt(dx * dx + dy * dy) || 1;
                    var idealDist = 100 + (1 - edge.weight) * 100;
                    
                    if (dist > idealDist) {
                        var force = (dist - idealDist) * attractionStrength * edge.weight;
                        sourceNode.vx += (dx / dist) * force;
                        sourceNode.vy += (dy / dist) * force;
                        targetNode.vx -= (dx / dist) * force;
                        targetNode.vy -= (dy / dist) * force;
                    }
                }
            });

            cloudNodes.forEach(function(node) {
                if (node.fixed) return;
                
                node.vx += (centerX - node.x) * centerPullStrength;
                node.vy += (centerY - node.y) * centerPullStrength;
                
                node.vx *= damping;
                node.vy *= damping;
                
                node.x += node.vx;
                node.y += node.vy;
                
                var margin = 50;
                node.x = Math.max(margin, Math.min(cloudCanvas.width - margin, node.x));
                node.y = Math.max(margin, Math.min(cloudCanvas.height - margin, node.y));
            });
        }

        function drawCloud() {
            if (!cloudCtx || !cloudNodes.length) return;

            cloudCtx.clearRect(0, 0, cloudCanvas.width, cloudCanvas.height);

            cloudEdges.forEach(function(edge) {
                var sourceNode = cloudNodes.find(function(n) { return n.id === edge.source; });
                var targetNode = cloudNodes.find(function(n) { return n.id === edge.target; });
                
                if (sourceNode && targetNode) {
                    cloudCtx.beginPath();
                    cloudCtx.moveTo(sourceNode.x, sourceNode.y);
                    cloudCtx.lineTo(targetNode.x, targetNode.y);
                    
                    var alpha = 0.2 + edge.weight * 0.6;
                    cloudCtx.strokeStyle = 'rgba(102, 126, 234, ' + alpha + ')';
                    cloudCtx.lineWidth = 1 + edge.weight * 4;
                    cloudCtx.stroke();
                }
            });

            cloudNodes.forEach(function(node) {
                var radius = 10 + (node.size || 1) * 5;
                var color = categoryColors[node.category] || '#95a5a6';
                
                var isHovered = hoveredNode && hoveredNode.id === node.id;
                
                cloudCtx.beginPath();
                cloudCtx.arc(node.x, node.y, radius, 0, 2 * Math.PI);
                
                var gradient = cloudCtx.createRadialGradient(
                    node.x - radius * 0.3, node.y - radius * 0.3, 0,
                    node.x, node.y, radius
                );
                gradient.addColorStop(0, isHovered ? '#fff' : lightenColor(color, 30));
                gradient.addColorStop(1, color);
                
                cloudCtx.fillStyle = gradient;
                cloudCtx.fill();
                
                if (isHovered) {
                    cloudCtx.strokeStyle = '#fff';
                    cloudCtx.lineWidth = 3;
                    cloudCtx.stroke();
                }
                
                cloudCtx.fillStyle = '#fff';
                cloudCtx.font = 'bold 11px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
                cloudCtx.textAlign = 'center';
                cloudCtx.textBaseline = 'middle';
                
                var title = node.title || '';
                var displayTitle = title.length > 8 ? title.substring(0, 8) + '...' : title;
                cloudCtx.fillText(displayTitle, node.x, node.y);
            });
        }

        function lightenColor(color, percent) {
            var num = parseInt(color.replace('#', ''), 16);
            var amt = Math.round(2.55 * percent);
            var R = (num >> 16) + amt;
            var G = (num >> 8 & 0x00FF) + amt;
            var B = (num & 0x0000FF) + amt;
            return '#' + (0x1000000 + 
                (R < 255 ? R < 1 ? 0 : R : 255) * 0x10000 + 
                (G < 255 ? G < 1 ? 0 : G : 255) * 0x100 + 
                (B < 255 ? B < 1 ? 0 : B : 255)
            ).toString(16).slice(1);
        }

        function bindEvents() {
            cloudCanvas.addEventListener('mousemove', handleCloudMouseMove);
            cloudCanvas.addEventListener('click', handleCloudClick);
            cloudCanvas.addEventListener('mouseleave', function() {
                hoveredNode = null;
                hideCloudTooltip();
            });
        }

        function handleCloudMouseMove(e) {
            var rect = cloudCanvas.getBoundingClientRect();
            var mouseX = e.clientX - rect.left;
            var mouseY = e.clientY - rect.top;

            hoveredNode = null;
            
            for (var i = cloudNodes.length - 1; i >= 0; i--) {
                var node = cloudNodes[i];
                var radius = 10 + (node.size || 1) * 5;
                var dx = mouseX - node.x;
                var dy = mouseY - node.y;
                var dist = Math.sqrt(dx * dx + dy * dy);
                
                if (dist <= radius) {
                    hoveredNode = node;
                    showCloudTooltip(node, e.clientX, e.clientY);
                    cloudCanvas.style.cursor = 'pointer';
                    return;
                }
            }
            
            cloudCanvas.style.cursor = 'default';
            hideCloudTooltip();
        }

        function handleCloudClick(e) {
            var rect = cloudCanvas.getBoundingClientRect();
            var mouseX = e.clientX - rect.left;
            var mouseY = e.clientY - rect.top;

            for (var i = cloudNodes.length - 1; i >= 0; i--) {
                var node = cloudNodes[i];
                var radius = 10 + (node.size || 1) * 5;
                var dx = mouseX - node.x;
                var dy = mouseY - node.y;
                var dist = Math.sqrt(dx * dx + dy * dy);
                
                if (dist <= radius) {
                    showArticleDetail(node);
                    return;
                }
            }
            
            closeArticleDetail();
        }

        function showCloudTooltip(node, x, y) {
            var tooltip = document.getElementById('cloudTooltip');
            if (!tooltip) return;

            document.getElementById('tooltipTitle').textContent = node.title || '无标题';
            document.getElementById('tooltipCategory').textContent = '分类: ' + (node.category || '未分类');
            document.getElementById('tooltipContent').textContent = 
                (node.content_preview || '点击查看详情').substring(0, 100) + '...';

            tooltip.style.left = (x + 15) + 'px';
            tooltip.style.top = (y + 15) + 'px';
            tooltip.classList.add('visible');
        }

        function hideCloudTooltip() {
            var tooltip = document.getElementById('cloudTooltip');
            if (tooltip) {
                tooltip.classList.remove('visible');
            }
        }

        function showArticleDetail(node) {
            var detail = document.getElementById('articleDetail');
            if (!detail) return;

            document.getElementById('detailTitle').textContent = node.title || '无标题';
            
            var metaHtml = '';
            if (node.category) {
                metaHtml += '<span class="article-detail-badge">' + escapeHtml(node.category) + '</span>';
            }
            if (node.publish_time) {
                metaHtml += '<span class="article-detail-badge" style="background: #2ecc71;">' + escapeHtml(node.publish_time) + '</span>';
            }
            document.getElementById('detailMeta').innerHTML = metaHtml;
            
            var content = node.content_preview || node.metadata?.content_preview || '暂无内容预览';
            document.getElementById('detailContent').textContent = content;
            
            var actionsHtml = '';
            if (node.url && node.url !== '#') {
                actionsHtml += '<a href="' + escapeHtml(node.url) + '" target="_blank" class="article-detail-btn">🔗 打开原文</a>';
            }
            document.getElementById('detailActions').innerHTML = actionsHtml;
            
            detail.classList.add('visible');
        }

        function closeArticleDetail() {
            var detail = document.getElementById('articleDetail');
            if (detail) {
                detail.classList.remove('visible');
            }
        }

        function startCloudAnimation() {
            isCloudAnimating = true;
            animateCloud();
        }

        function stopCloudAnimation() {
            isCloudAnimating = false;
            if (cloudAnimationId) {
                cancelAnimationFrame(cloudAnimationId);
                cloudAnimationId = null;
            }
        }

        function toggleCloudAnimation() {
            if (isCloudAnimating) {
                stopCloudAnimation();
            } else {
                startCloudAnimation();
            }
        }

        function resetCloudView() {
            initCloudPhysics();
        }

        function animateCloud() {
            if (!isCloudAnimating) return;

            updateCloudPhysics();
            drawCloud();

            cloudAnimationId = requestAnimationFrame(animateCloud);
        }

        function escapeHtml(text) {
            if (!text) return '';
            var div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', init);
        } else {
            init();
        }
    </script>
</body>
</html>
'''

    CATEGORY_COLORS = {
        "政治": "#e74c3c",
        "经济": "#3498db",
        "科技": "#2ecc71",
        "文化": "#9b59b6",
        "教育": "#f39c12",
        "体育": "#1abc9c",
        "娱乐": "#e91e63",
        "社会": "#34495e",
        "国际": "#00bcd4",
        "军事": "#795548",
        "未分类": "#95a5a6"
    }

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
    def _get_color_for_category(cls, category: str) -> str:
        """获取分类对应的颜色"""
        return cls.CATEGORY_COLORS.get(category, cls.CATEGORY_COLORS["未分类"])

    @classmethod
    def _generate_cloud_legend(cls, categories: List[str]) -> str:
        """生成云图图例"""
        legend_items = []
        for category in categories:
            color = cls._get_color_for_category(category)
            legend_item = cls._render_template(
                cls.CLOUD_LEGEND_ITEM_TEMPLATE,
                color=color,
                category=cls._escape_html(category)
            )
            legend_items.append(legend_item)
        return "\n".join(legend_items)

    @classmethod
    def _generate_insight_cards(cls, insights) -> str:
        """生成洞察卡片（支持字符串列表或字典列表）"""
        if not insights:
            return ""
        
        insight_cards = []
        for i, insight in enumerate(insights, 1):
            if isinstance(insight, str):
                title = f"洞察 {i}"
                content = insight
            elif isinstance(insight, dict):
                title = insight.get("title", f"洞察 {i}")
                content = insight.get("content", "")
            else:
                continue
            
            if content:
                card = cls._render_template(
                    cls.CLOUD_INSIGHT_CARD_TEMPLATE,
                    insight_title=cls._escape_html(title),
                    insight_content=cls._escape_html(content)
                )
                insight_cards.append(card)
        
        if insight_cards:
            return cls._render_template(
                cls.CLOUD_INSIGHTS_SECTION_TEMPLATE,
                insight_cards="\n".join(insight_cards)
            )
        return ""

    @classmethod
    def generate_html(
        cls, 
        articles, 
        output_path=None, 
        website_name="未知网站", 
        website_url="", 
        website_description="自动抓取与智能分类", 
        news_summary=None, 
        interested_categories: list = None,
        correlation_cloud_data: Dict = None,
        cloud_analysis: Dict = None
    ):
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
            correlation_cloud_data: 相关性云图数据
            cloud_analysis: 云图分析结果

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
        
        if correlation_cloud_data:
            category_nav_links.append(cls.CORRELATION_CLOUD_NAV_LINK)
        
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

        cloud_section = ""
        cloud_analysis_section = ""
        cloud_page_path = None
        
        if correlation_cloud_data:
            nodes = correlation_cloud_data.get("nodes", [])
            edges = correlation_cloud_data.get("edges", [])
            groups = correlation_cloud_data.get("groups", [])
            
            categories = [g.get("name", "") for g in groups] if groups else list(articles_by_category.keys())
            legend_items = cls._generate_cloud_legend(categories)
            
            if output_path:
                base_dir = os.path.dirname(os.path.abspath(output_path))
                cloud_data_path = os.path.join(base_dir, "cloud_data.json")
                cloud_page_path = os.path.join(base_dir, "cloud_visualization.html")
                
                with open(cloud_data_path, "w", encoding="utf-8") as f:
                    json.dump(correlation_cloud_data, f, ensure_ascii=False, default=str, indent=2)
                
                cloud_page_html = cls._render_template(
                    cls.STANDALONE_CLOUD_PAGE_TEMPLATE,
                    website_name=cls._escape_html(website_name),
                    report_url="news_report.html",
                    node_count=len(nodes),
                    edge_count=len(edges),
                    legend_items=legend_items,
                    category_colors_json=json.dumps(cls.CATEGORY_COLORS, ensure_ascii=False)
                )
                
                with open(cloud_page_path, "w", encoding="utf-8") as f:
                    f.write(cloud_page_html)
                
                print(f"  [云图] 独立云图页面已生成: {cloud_page_path}")
                print(f"  [云图] 云图数据文件已生成: {cloud_data_path}")
            
            cloud_link_section = f'''
                <div class="cloud-section" id="correlation-cloud">
                    <div class="cloud-header">
                        <span class="cloud-badge">🌐 相关性云图</span>
                        <span class="cloud-stats">{len(nodes)} 篇文章 · {len(edges)} 条关联</span>
                    </div>
                    <div style="padding: 40px; text-align: center; background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); border-radius: 0 0 12px 12px;">
                        <div style="font-size: 4rem; margin-bottom: 20px;">🌐</div>
                        <h3 style="margin-bottom: 15px; color: #1a1a2e;">相关性云图已生成</h3>
                        <p style="margin-bottom: 25px; color: #666;">点击下方按钮在新页面中查看交互式云图</p>
                        <a href="cloud_visualization.html" target="_blank" style="display: inline-block; padding: 15px 40px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: #fff; text-decoration: none; border-radius: 25px; font-size: 1.1rem; font-weight: 600; transition: all 0.3s ease; box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);">
                            🔍 打开交互式云图
                        </a>
                        <p style="margin-top: 15px; font-size: 0.85rem; color: #888;">点击节点查看文章详情 · 支持力导向动画</p>
                    </div>
                </div>
            '''
            cloud_section = cloud_link_section
            
            if cloud_analysis:
                analysis_content = cloud_analysis.get("full_analysis", "")
                insights = cloud_analysis.get("key_insights", [])
                
                insights_section = cls._generate_insight_cards(insights)
                
                cloud_analysis_section = cls._render_template(
                    cls.CLOUD_ANALYSIS_SECTION_TEMPLATE,
                    analysis_content=cls._escape_html(analysis_content).replace("\n", "<br>"),
                    insights_section=insights_section
                )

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

        if correlation_cloud_data and cloud_script:
            script_placeholder = '        if (document.readyState === \'loading\') {'
            if script_placeholder in html:
                html = html.replace(script_placeholder, cloud_script + '\n        if (document.readyState === \'loading\') {')
            else:
                html = html.replace('    </script>', cloud_script + '    </script>')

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
