# 互联网内容爬虫与分类系统

基于Python的互联网内容爬虫系统，支持任意新闻网站的文章抓取、AI智能分类和可视化展示。

## 功能特性

- **智能网站识别**：支持网站名（如"新华网"）或完整URL输入
- **通用爬虫**：自动抓取目标网站当日发布的文章
- **AI分类**：调用大模型API进行智能分类
- **可视化输出**：生成美观的HTML报告
- **新闻简报**：自动汇总生成新闻简报
- **深度探索**：搜索相关新闻，分析事件发展脉络
- **兴趣定制**：支持选择感兴趣的领域进行详细展示

## 快速开始

### 环境要求
- Python 3.8+
- pip 包管理器

### 安装步骤

```bash
cd text_classification
pip install -r requirements.txt
```

### API配置

1. 复制 `.env.example` 为 `.env`：
```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

2. 编辑 `.env` 文件，填入你的API密钥：
```env
MODEL_PROVIDER=deepseek
API_KEY=你的API密钥
MODEL_NAME=deepseek-chat
```

支持的模型提供商：
- **DeepSeek**（推荐）: https://platform.deepseek.com/
- **智谱AI**: https://open.bigmodel.cn/
- **硅基流动**: https://cloud.siliconflow.cn/

### 运行程序

**方式一：Web界面（推荐）**
```bash
python web_app.py
```
然后在浏览器访问显示的地址（通常是 http://localhost:5000）

**方式二：GUI界面**
```bash
python main.py
```

## 项目结构

```
text_classification/
├── main.py              # GUI入口
├── web_app.py           # Web入口（Flask）
├── deep_explorer.py     # 深度探索模块
├── text_classifier.py   # AI分类模块
├── html_outputter.py    # HTML输出模块
├── config.py            # 配置文件
├── requirements.txt     # 依赖列表
├── .env.example         # 环境变量示例
├── .env                 # 环境变量配置
├── templates/           # HTML模板
└── README.md            # 本文档
```

## 注意事项

- API密钥请妥善保管，不要提交到公开仓库
- 免费API有调用限制，请合理使用
- 抓取的内容仅供学习研究使用
- 请尊重目标网站的robots.txt规定

## 许可证

MIT License
