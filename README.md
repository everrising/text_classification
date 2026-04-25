# 互联网内容爬虫与分类系统

一个基于Python的互联网内容爬虫系统，能够根据用户输入的网站名或网址，自动抓取目标网站当日发布的文章，使用免费大模型API进行文本分类，并以可视化HTML页面展示分类结果和新闻简报。

## 功能特性

- **智能网站识别**：支持用户输入网站名（如"新华网"、"人民网"）或完整URL，系统自动识别并分析目标网站
- **通用爬虫模块**：自动抓取目标网站当日发布的文章
- **数据清洗**：对抓取的文章内容进行清洗，去除HTML标签、特殊字符等
- **智能分类**：调用免费大模型API对文章进行自动分类
- **可视化输出**：生成美观的HTML报告，展示分类结果
- **新闻简报**：自动汇总所有文章内容，生成简洁的新闻简报
- **Web界面**：提供可视化Web界面，方便用户输入和操作
- **多模型支持**：支持DeepSeek、智谱AI、硅基流动等多种免费API

## 快速开始

### 环境要求

- Python 3.8+
- pip 包管理器

### 安装步骤

1. 克隆项目（或直接下载代码）

```bash
cd text_classification
```

2. 安装依赖包

```bash
pip install -r requirements.txt
```

## API配置指南

### 1. 复制配置文件

将 `.env.example` 复制为 `.env`：

```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

### 2. 获取API密钥

本系统支持以下免费大模型API提供商，请选择其中一个：

#### 选项A: DeepSeek API（推荐）

DeepSeek 提供免费的API调用额度，适合测试使用。

**获取步骤：**
1. 访问 https://platform.deepseek.com/
2. 注册/登录账号
3. 进入「API Keys」页面
4. 点击「Create New Key」创建新密钥
5. 复制生成的API Key

**配置示例：**
```
MODEL_PROVIDER=deepseek
API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxx
MODEL_NAME=deepseek-chat
```

#### 选项B: 智谱AI API

智谱AI提供免费额度的API调用。

**获取步骤：**
1. 访问 https://open.bigmodel.cn/
2. 注册/登录账号
3. 进入「控制台」->「API Keys」
4. 查看或创建新的API Key

**配置示例：**
```
MODEL_PROVIDER=zhipu
API_KEY=xxxxxxxxxxxxxxxxxxxxxx
MODEL_NAME=glm-4-flash
```

#### 选项C: 硅基流动 API

硅基流动提供大量免费模型的API调用。

**获取步骤：**
1. 访问 https://cloud.siliconflow.cn/
2. 注册/登录账号
3. 进入「API密钥」页面
4. 创建新的API Key

**配置示例：**
```
MODEL_PROVIDER=siliconflow
API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxx
MODEL_NAME=Qwen/Qwen2-7B-Instruct
```

### 3. 编辑 .env 文件

打开 `.env` 文件，填入你的API密钥：

```env
# 选择模型提供商: deepseek, zhipu, siliconflow
MODEL_PROVIDER=deepseek

# 你的API密钥
API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxx

# 模型名称（可选，不填则使用默认模型）
MODEL_NAME=

# API 基础地址（可选，用于自定义API端点）
API_BASE_URL=
```

## 使用方法

### 方式一：Web界面（推荐）

```bash
python web_app.py
```

然后在浏览器中访问：http://localhost:5000

在Web界面中输入网站名或网址，点击"开始爬取"按钮即可。

### 方式二：GUI界面

```bash
python main.py
```

程序将启动图形界面，在界面中输入网站名或网址即可。

### 程序执行流程

1. **网站分析**：根据用户输入的网站名或网址，分析确定目标网站
2. **初始化模块**：加载爬虫、数据清洗和文本分类模块
3. **抓取文章**：从目标网站首页和各频道抓取当日发布的文章
4. **清洗数据**：对文章内容进行清洗处理
5. **文本分类**：调用API对每篇文章进行分类
6. **生成简报**：调用API汇总所有文章，生成新闻简报
7. **输出结果**：生成可视化HTML报告并在浏览器中打开

### 支持的输入格式

系统支持多种输入格式：
- 网站名：如"新华网"、"人民网"、"腾讯新闻"
- 完整URL：如"https://www.baidu.com"
- 描述性文字：如"科技新闻网站"

## 分类系统说明

### 默认分类列表

系统使用以下10个默认分类：

| 分类 | 说明 |
|------|------|
| 政治 | 政治新闻、政策法规、政府公告等 |
| 经济 | 经济政策、金融市场、产业动态等 |
| 科技 | 科学研究、技术创新、互联网科技等 |
| 文化 | 文化艺术、历史传承、文学艺术等 |
| 教育 | 教育政策、学校动态、考试信息等 |
| 体育 | 体育赛事、运动员动态、体育产业等 |
| 娱乐 | 娱乐新闻、影视音乐、明星动态等 |
| 社会 | 社会民生、公共服务、突发事件等 |
| 国际 | 国际新闻、国际关系、全球动态等 |
| 军事 | 军事新闻、国防建设、武器装备等 |

### 自定义分类

如需修改分类列表，请编辑 `config.py` 文件中的 `DEFAULT_CATEGORIES` 变量：

```python
DEFAULT_CATEGORIES = [
    "政治", "经济", "科技", "文化", "教育",
    "体育", "娱乐", "社会", "国际", "军事"
]
```

## 分类提示词说明

系统使用精心设计的提示词引导AI模型进行准确分类。提示词位于 `text_classifier.py` 文件中：

```python
CLASSIFICATION_PROMPT = """你是一位专业的新闻内容分类专家。请根据以下文章内容，将其归类到最合适的一个分类中。

可选分类列表：
{categories}

文章内容：
{article_text}

请严格按照以下JSON格式输出，不要添加任何其他内容：
{{
    "category": "分类名称",
    "confidence": 0.95,
    "reason": "简要说明为什么选择这个分类"
}}

要求：
1. 必须从给定的分类列表中选择一个最合适的分类
2. confidence 是0到1之间的浮数字，表示你对这个分类的确信程度
3. reason 用1-2句话简要说明分类理由
4. 输出必须是有效的JSON格式，不要包含markdown代码块标记
"""
```

提示词特点：
- 明确角色定位（专业新闻分类专家）
- 提供明确的分类选项
- 要求结构化JSON输出
- 包含置信度和分类理由，提高可解释性

## 项目结构

```
text_classification/
├── main.py              # GUI程序入口
├── web_app.py           # Web程序入口（Flask）
├── crawler.py           # 新华网专用爬虫模块
├── universal_crawler.py # 通用爬虫模块（支持任意网站）
├── website_analyzer.py  # 网站分析模块（解析用户输入）
├── data_cleaner.py      # 数据清洗模块
├── text_classifier.py   # 文本分类和摘要模块
├── html_outputter.py    # HTML输出模块
├── gui.py               # GUI界面模块
├── config.py            # 配置文件
├── requirements.txt     # 依赖包列表
├── .env.example         # 环境变量示例
├── .env                 # 环境变量配置（需手动创建）
├── news_report.html     # 生成的HTML报告
└── README.md            # 本文档
```

## 模块说明

### web_app.py
- Flask Web应用入口
- 提供可视化Web界面
- 处理用户输入和异步任务

### universal_crawler.py
- `UniversalCrawler` 类：通用爬虫，支持任意网站
- 主要功能：
  - 从任意网站首页提取文章链接
  - 抓取单篇文章的标题、内容、发布时间
  - 过滤出当日发布的文章

### website_analyzer.py
- `WebsiteAnalyzer` 类：网站分析器
- 主要功能：
  - 解析用户输入的网站名或URL
  - 支持常见网站名称自动映射
  - 调用大模型API分析模糊输入

### text_classifier.py
- `TextClassifier` 类：负责文本分类和摘要
- 主要功能：
  - 构建分类提示词
  - 调用大模型API进行分类
  - 解析API返回的JSON结果
  - 支持批量分类
  - 支持文章摘要生成（新闻简报）

### html_outputter.py
- `HTMLOutputter` 类：HTML输出器
- 主要功能：
  - 生成美观的可视化HTML报告
  - 支持动态网站名称显示
  - 包含新闻简报展示区域

### gui.py
- `CrawlerGUI` 类：tkinter图形界面
- 主要功能：
  - 提供简单的图形输入界面
  - 显示运行日志

### config.py
- 存储系统配置
- 包含默认分类列表
- 支持多模型提供商配置

## 常见问题

### Q1: 运行时提示 "API Key 未配置"
**A:** 请确保：
1. 已将 `.env.example` 复制为 `.env`
2. 在 `.env` 文件中正确填写了 `API_KEY`
3. API密钥是有效的（可在对应平台的控制台验证）

### Q2: 无法抓取到目标网站文章
**A:** 可能原因：
1. 网络连接问题，请检查网络
2. 目标网站页面结构可能已更新，需要调整爬虫规则
3. 网站可能有反爬虫机制
4. 系统会自动使用示例数据进行测试，不影响分类功能

### Q3: API调用失败
**A:** 请检查：
1. API密钥是否正确
2. 账户是否有足够的额度
3. 网络是否能访问API服务商
4. 查看控制台的错误信息，根据提示调整

### Q4: 分类结果不准确
**A:** 可以尝试：
1. 切换不同的模型提供商
2. 修改 `text_classifier.py` 中的提示词
3. 调整 `config.py` 中的分类列表，使其更符合你的需求

## 注意事项

1. **API额度**：免费API通常有调用限制，请合理使用
2. **调用频率**：程序已内置延迟机制，避免触发API限流
3. **数据使用**：抓取的内容仅供学习研究使用，请遵守相关法律法规
4. **网站规则**：请尊重目标网站的robots.txt规定和服务条款

## 扩展建议

1. **添加更多新闻源**：扩展 `crawler.py` 支持其他新闻网站
2. **数据持久化**：将分类结果保存到数据库或文件
3. **定时任务**：使用 `schedule` 或 `APScheduler` 实现定时抓取
4. **Web界面**：使用 `Flask` 或 `FastAPI` 添加Web展示界面
5. **关键词提取**：添加关键词提取功能，增强内容理解

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
