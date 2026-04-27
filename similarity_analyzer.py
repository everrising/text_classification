import json
import re
import time
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass

import requests

from config import get_model_config


CATEGORY_KEYWORDS = {
    "科技": {"科技", "技术", "人工智能", "AI", "机器人", "算法", "芯片", "互联网", "数字", "智能", "创新", "研发", "专利", "5G", "大数据", "云计算", "区块链", "元宇宙", "量子", "航天", "卫星", "新能源", "电动车", "电池"},
    "经济": {"经济", "金融", "股市", "股票", "基金", "投资", "银行", "保险", "证券", "期货", "外汇", "贸易", "GDP", "通胀", "降息", "加息", "汇率", "人民币", "美元", "企业", "公司", "上市", "并购", "财报", "营收", "利润"},
    "政治": {"政治", "政策", "政府", "国务院", "中央", "省委", "市委", "人大", "政协", "选举", "总书记", "主席", "总理", "部长", "书记", "改革", "制度", "法律", "法规", "决议", "会议", "公报"},
    "军事": {"军事", "军队", "国防", "战争", "演习", "导弹", "战机", "军舰", "坦克", "武器", "装备", "部队", "军人", "军衔", "战区", "军区", "海军", "空军", "陆军", "火箭军"},
    "文化": {"文化", "艺术", "文学", "电影", "电视", "音乐", "戏剧", "舞蹈", "美术", "书法", "摄影", "博物馆", "展览", "演出", "非遗", "传统", "历史", "考古", "文物", "古籍"},
    "教育": {"教育", "学校", "大学", "中学", "小学", "学生", "教师", "教授", "博士", "硕士", "高考", "考研", "考试", "课程", "教材", "培训", "学习", "留学", "奖学金"},
    "体育": {"体育", "运动", "足球", "篮球", "排球", "网球", "乒乓球", "羽毛球", "游泳", "田径", "体操", "跳水", "举重", "射击", "射箭", "赛马", "赛车", "电竞", "奥运会", "世界杯", "亚运会", "锦标赛", "联赛", "冠军", "亚军", "季军"},
    "娱乐": {"娱乐", "明星", "演员", "歌手", "导演", "电影", "电视剧", "综艺", "节目", "演唱会", "粉丝", "追星", "绯闻", "结婚", "离婚", "恋情", "八卦", "热搜"},
    "社会": {"社会", "民生", "人民", "群众", "社区", "街道", "乡村", "农村", "城市", "建设", "发展", "扶贫", "就业", "失业", "工资", "收入", "消费", "物价", "房价", "医疗", "医院", "医生", "患者"},
    "国际": {"国际", "全球", "世界", "外国", "美国", "中国", "日本", "韩国", "欧洲", "亚洲", "非洲", "美洲", "大洋洲", "联合国", "WTO", "北约", "欧盟", "东盟", "G20", "外交", "访问", "会晤", "峰会", "协议"},
    "环保": {"环保", "环境", "生态", "绿色", "低碳", "节能", "减排", "碳中和", "碳达峰", "气候", "变暖", "污染", "治理", "保护", "自然", "野生", "动物", "植物", "森林", "海洋", "水资源"},
    "健康": {"健康", "医疗", "医院", "医生", "患者", "药品", "疫苗", "疫情", "病毒", "新冠", "流感", "癌症", "慢性病", "体检", "预防", "治疗", "康复", "中医", "西医", "保健"},
    "法律": {"法律", "法院", "法官", "律师", "案件", "诉讼", "判决", "裁决", "合同", "协议", "条款", "违法", "犯罪", "刑罚", "拘留", "逮捕", "起诉", "辩护", "公证", "仲裁"},
}

RELATED_CATEGORIES = {
    ("科技", "经济"), ("经济", "科技"),
    ("科技", "教育"), ("教育", "科技"),
    ("经济", "金融"), ("金融", "经济"),
    ("政治", "国际"), ("国际", "政治"),
    ("政治", "法律"), ("法律", "政治"),
    ("社会", "民生"), ("民生", "社会"),
    ("健康", "医疗"), ("医疗", "健康"),
    ("环保", "生态"), ("生态", "环保"),
    ("文化", "教育"), ("教育", "文化"),
    ("娱乐", "文化"), ("文化", "娱乐"),
}

STOP_WORDS = {"的", "了", "是", "在", "有", "和", "与", "或", "及", "等", "也", "都", "就", "才", "这", "那", "之", "于", "为", "对", "把", "被", "让", "给", "向", "从", "以", "而", "且", "但", "并", "或", "因为", "所以", "虽然", "但是", "如果", "只要", "只有", "无论", "不管", "即使", "既然", "与其", "不如", "又", "既", "也", "更", "还", "再", "已", "曾", "将", "要", "会", "能", "可以", "应该", "必须", "一定", "可能", "也许", "大概", "如何", "什么", "怎么", "为什么", "哪", "谁", "多少", "几", "我", "你", "他", "她", "它", "我们", "你们", "他们", "它们", "这个", "那个", "这些", "那些", "这里", "那里", "今天", "明天", "昨天", "今年", "明年", "去年", "第一", "第二", "第三", "首先", "其次", "最后", "一个", "两个", "三个", "一些", "许多", "很", "非常", "特别", "比较", "相当", "更加", "最", "太", "更", "还", "又", "再", "已", "正在", "即将", "已经"}


def extract_keywords(text: str, min_length: int = 2) -> Set[str]:
    """从文本中提取关键词（简单分词）"""
    if not text:
        return set()
    
    text = text.lower()
    words = set()
    
    chinese_chars = re.findall(r'[\u4e00-\u9fa5]+', text)
    for chars in chinese_chars:
        for i in range(len(chars) - min_length + 1):
            for j in range(min_length, min(5, len(chars) - i) + 1):
                word = chars[i:i+j]
                if word not in STOP_WORDS and len(word) >= min_length:
                    words.add(word)
    
    english_words = re.findall(r'[a-zA-Z]{2,}', text)
    for word in english_words:
        if word.lower() not in STOP_WORDS:
            words.add(word.upper())
    
    numbers = re.findall(r'\d+(?:\.\d+)?%?', text)
    words.update(numbers)
    
    return words


def calculate_keyword_similarity(words_a: Set[str], words_b: Set[str]) -> float:
    """计算关键词相似度（Jaccard相似度）"""
    if not words_a or not words_b:
        return 0.0
    
    intersection = len(words_a & words_b)
    union = len(words_a | words_b)
    
    if union == 0:
        return 0.0
    
    return intersection / union


def get_category_similarity(cat_a: str, cat_b: str) -> float:
    """计算分类相似度"""
    if not cat_a or not cat_b:
        return 0.3
    
    if cat_a == cat_b:
        return 1.0
    
    if (cat_a, cat_b) in RELATED_CATEGORIES:
        return 0.7
    
    return 0.2


FAST_SIMILARITY_PROMPT = """快速分析两篇文章的相似度，只需输出JSON。

文章A: {title_a} ({category_a})
文章B: {title_b} ({category_b})

只需输出JSON，不要其他内容：
{{"similarity": 0.75, "same_domain": true}}

说明：
- similarity: 0-1之间的浮点数，表示整体相似度
- same_domain: 是否同领域（true/false）

快速判断规则：
1. 标题关键词重叠多 → 相似度高
2. 分类相同 → same_domain=true
3. 分类相关（如"科技"和"互联网"）→ same_domain=true
"""


SIMILARITY_PROMPT = """分析以下两篇文章的相似度，快速输出JSON。

【文章A】
标题：{title_a}
分类：{category_a}
内容摘要：{content_a}

【文章B】
标题：{title_b}
分类：{category_b}
内容摘要：{content_b}

输出JSON格式（只输出JSON，不要其他内容）：
{{
    "overall_similarity": 0.85,
    "domain_similarity": 0.90,
    "theme_similarity": 0.80,
    "event_similarity": 0.75,
    "keyword_overlap": 0.85,
    "context_consistency": 0.80,
    "analysis_summary": "简要说明相似性评估的理由",
    "shared_domains": ["领域1"],
    "related_keywords": ["关键词1"]
}}

要求：
- 所有相似度分数均为0到1之间的浮点数
- overall_similarity 是综合评估的总相似度
- 只输出有效的JSON，不要markdown标记
"""


DOMAIN_SIMILARITY_PROMPT = """快速分析两篇文章的领域相似度，只需输出JSON。

文章A: {title_a} ({category_a})
文章B: {title_b} ({category_b})

输出JSON：
{{
    "same_domain": true,
    "domain_similarity_score": 0.95,
    "primary_domain": "主要领域",
    "secondary_domains": [],
    "analysis": "简要说明判断依据"
}}

只输出JSON，不要其他内容。"""


@dataclass
class SimilarityResult:
    """相似度分析结果"""
    article_a_id: str
    article_b_id: str
    overall_similarity: float
    domain_similarity: float
    theme_similarity: float
    event_similarity: float
    keyword_overlap: float
    context_consistency: float
    analysis_summary: str
    shared_domains: List[str]
    related_keywords: List[str]
    
    def meets_threshold(self, threshold: float = 0.6) -> bool:
        """检查总相似度是否达到阈值"""
        return self.overall_similarity >= threshold
    
    def meets_domain_threshold(self, threshold: float = 0.7) -> bool:
        """检查领域相似度是否达到阈值"""
        return self.domain_similarity >= threshold


class SimilarityAnalyzer:
    """文章相似度分析器 - 使用大模型API进行综合思维评估"""
    
    DEFAULT_MAX_RETRIES = 3
    DEFAULT_RETRY_DELAY = 2.0
    DEFAULT_TIMEOUT = 90
    DEFAULT_SIMILARITY_THRESHOLD = 0.6
    DEFAULT_DOMAIN_THRESHOLD = 0.7
    
    def __init__(self, max_retries: int = None, retry_delay: float = None, timeout: int = None):
        """
        初始化相似度分析器
        
        Args:
            max_retries: API调用最大重试次数
            retry_delay: 重试间隔时间（秒）
            timeout: API调用超时时间（秒）
        """
        self.config = get_model_config()
        self.api_key = self.config.get("api_key", "")
        self.model_name = self.config.get("model_name", "")
        self.base_url = self.config.get("base_url", "")
        self.provider = self.config.get("provider", "deepseek")
        
        self.max_retries = max_retries if max_retries is not None else self.DEFAULT_MAX_RETRIES
        self.retry_delay = retry_delay if retry_delay is not None else self.DEFAULT_RETRY_DELAY
        self.timeout = timeout if timeout is not None else self.DEFAULT_TIMEOUT
        
        if not self.api_key:
            raise ValueError("API Key 未配置，请在 .env 文件中设置 API_KEY")
    
    def analyze_pair(
        self,
        article_a: Dict,
        article_b: Dict,
        use_local_mode: bool = True,
        use_fast_mode: bool = False,
        use_domain_focus: bool = False
    ) -> Optional[SimilarityResult]:
        """
        分析两篇文章的相似度
        
        Args:
            article_a: 第一篇文章字典，需包含 title, category, cleaned_content 或 content
            article_b: 第二篇文章字典
            use_local_mode: 是否使用本地模式（默认True，不调用API，仅基于标题和分类计算，最快）
            use_fast_mode: 是否使用快速API模式（调用API但使用简化提示词）
            use_domain_focus: 是否使用领域聚焦模式（只评估领域相似度）
        
        Returns:
            SimilarityResult 对象，如果失败返回 None
        """
        title_a = article_a.get("title", "无标题")
        title_b = article_b.get("title", "无标题")
        category_a = article_a.get("category", "未分类")
        category_b = article_b.get("category", "未分类")
        
        content_a = article_a.get("cleaned_content", article_a.get("content", ""))
        content_b = article_b.get("cleaned_content", article_b.get("content", ""))
        
        content_a_preview = content_a[:200] if content_a else ""
        content_b_preview = content_b[:200] if content_b else ""
        
        if len(content_a_preview) < len(content_a) if content_a else 0:
            content_a_preview += "..."
        if len(content_b_preview) < len(content_b) if content_b else 0:
            content_b_preview += "..."
        
        article_a_id = article_a.get("url", title_a)
        article_b_id = article_b.get("url", title_b)
        
        if use_local_mode:
            return self._analyze_local_pair(
                article_a_id, article_b_id,
                title_a, title_b,
                category_a, category_b
            )
        elif use_fast_mode:
            return self._analyze_fast_pair(
                article_a_id, article_b_id,
                title_a, title_b,
                category_a, category_b
            )
        elif use_domain_focus:
            return self._analyze_domain_pair(
                article_a_id, article_b_id,
                title_a, title_b,
                category_a, category_b,
                content_a_preview, content_b_preview
            )
        else:
            return self._analyze_full_pair(
                article_a_id, article_b_id,
                title_a, title_b,
                category_a, category_b,
                content_a_preview, content_b_preview
            )
    
    def _analyze_local_pair(
        self,
        article_a_id: str,
        article_b_id: str,
        title_a: str,
        title_b: str,
        category_a: str,
        category_b: str
    ) -> SimilarityResult:
        """
        执行本地相似度分析（不调用API，最快）
        
        基于以下因素计算：
        1. 分类相似度（权重最高）
        2. 标题关键词重叠（Jaccard相似度）
        3. 领域关键词匹配
        """
        print(f"\n[本地相似度分析] 正在分析:")
        print(f"  文章A: {title_a[:40]}...")
        print(f"  文章B: {title_b[:40]}...")
        
        category_sim = get_category_similarity(category_a, category_b)
        
        title_keywords_a = extract_keywords(title_a)
        title_keywords_b = extract_keywords(title_b)
        title_sim = calculate_keyword_similarity(title_keywords_a, title_keywords_b)
        
        domain_keywords_a = CATEGORY_KEYWORDS.get(category_a, set())
        domain_keywords_b = CATEGORY_KEYWORDS.get(category_b, set())
        
        title_in_domain_a = len(title_keywords_a & domain_keywords_a) > 0
        title_in_domain_b = len(title_keywords_b & domain_keywords_b) > 0
        
        shared_keywords = title_keywords_a & title_keywords_b
        shared_domains = []
        if category_a == category_b:
            shared_domains = [category_a]
        elif (category_a, category_b) in RELATED_CATEGORIES:
            shared_domains = [category_a, category_b]
        
        domain_sim = category_sim
        
        if category_a == category_b:
            base_similarity = 0.6
        elif (category_a, category_b) in RELATED_CATEGORIES:
            base_similarity = 0.4
        else:
            base_similarity = 0.15
        
        keyword_bonus = title_sim * 0.4
        
        if title_in_domain_a and title_in_domain_b:
            domain_bonus = 0.15
        else:
            domain_bonus = 0.0
        
        overall_similarity = min(0.95, base_similarity + keyword_bonus + domain_bonus)
        
        analysis_parts = []
        if category_a == category_b:
            analysis_parts.append(f"同属【{category_a}】领域")
        elif (category_a, category_b) in RELATED_CATEGORIES:
            analysis_parts.append(f"领域相关【{category_a}】↔【{category_b}】")
        else:
            analysis_parts.append(f"领域不同【{category_a}】vs【{category_b}】")
        
        if shared_keywords:
            common_words = list(shared_keywords)[:3]
            analysis_parts.append(f"标题关键词重叠: {', '.join(common_words)}")
        
        analysis_summary = "；".join(analysis_parts) + f"（相似度: {overall_similarity:.1%}）"
        
        result = SimilarityResult(
            article_a_id=article_a_id,
            article_b_id=article_b_id,
            overall_similarity=overall_similarity,
            domain_similarity=domain_sim,
            theme_similarity=overall_similarity * 0.9,
            event_similarity=overall_similarity * 0.6,
            keyword_overlap=title_sim,
            context_consistency=overall_similarity * 0.7,
            analysis_summary=analysis_summary,
            shared_domains=shared_domains,
            related_keywords=list(shared_keywords)[:5]
        )
        
        print(f"  [本地分析结果] 整体相似度: {overall_similarity:.1%}, 领域相似度: {domain_sim:.1%}")
        
        return result
    
    def _analyze_fast_pair(
        self,
        article_a_id: str,
        article_b_id: str,
        title_a: str,
        title_b: str,
        category_a: str,
        category_b: str
    ) -> Optional[SimilarityResult]:
        """执行快速API相似度分析（调用API但使用简化提示词）"""
        prompt = FAST_SIMILARITY_PROMPT.format(
            title_a=title_a,
            title_b=title_b,
            category_a=category_a,
            category_b=category_b
        )
        
        print(f"\n[快速API相似度分析] 正在分析:")
        print(f"  文章A: {title_a[:40]}...")
        print(f"  文章B: {title_b[:40]}...")
        
        try:
            response = self._call_api(prompt, max_tokens=100, is_fast_mode=True)
            if response:
                result = self._parse_fast_response(response)
                if result:
                    similarity = result.get("similarity", 0.0)
                    same_domain = result.get("same_domain", False)
                    
                    domain_sim = similarity if same_domain else similarity * 0.5
                    
                    return SimilarityResult(
                        article_a_id=article_a_id,
                        article_b_id=article_b_id,
                        overall_similarity=similarity,
                        domain_similarity=domain_sim,
                        theme_similarity=similarity * 0.9,
                        event_similarity=similarity * 0.7,
                        keyword_overlap=similarity * 0.8,
                        context_consistency=similarity * 0.85,
                        analysis_summary=f"快速API分析：领域{'相同' if same_domain else '不同'}，整体相似度 {similarity:.1%}",
                        shared_domains=[category_a] if same_domain else [],
                        related_keywords=[]
                    )
        except Exception as e:
            print(f"  [快速API相似度分析失败] {e}")
        
        return None
    
    def _analyze_full_pair(
        self,
        article_a_id: str,
        article_b_id: str,
        title_a: str,
        title_b: str,
        category_a: str,
        category_b: str,
        content_a: str,
        content_b: str
    ) -> Optional[SimilarityResult]:
        """执行完整的相似度分析"""
        prompt = SIMILARITY_PROMPT.format(
            title_a=title_a,
            title_b=title_b,
            category_a=category_a,
            category_b=category_b,
            content_a=content_a,
            content_b=content_b
        )
        
        print(f"\n[相似度分析] 正在分析:")
        print(f"  文章A: {title_a[:40]}...")
        print(f"  文章B: {title_b[:40]}...")
        
        try:
            response = self._call_api(prompt)
            if response:
                result = self._parse_similarity_response(response)
                if result:
                    return SimilarityResult(
                        article_a_id=article_a_id,
                        article_b_id=article_b_id,
                        overall_similarity=result.get("overall_similarity", 0.0),
                        domain_similarity=result.get("domain_similarity", 0.0),
                        theme_similarity=result.get("theme_similarity", 0.0),
                        event_similarity=result.get("event_similarity", 0.0),
                        keyword_overlap=result.get("keyword_overlap", 0.0),
                        context_consistency=result.get("context_consistency", 0.0),
                        analysis_summary=result.get("analysis_summary", ""),
                        shared_domains=result.get("shared_domains", []),
                        related_keywords=result.get("related_keywords", [])
                    )
        except Exception as e:
            print(f"  [相似度分析失败] {e}")
        
        return None
    
    def _analyze_domain_pair(
        self,
        article_a_id: str,
        article_b_id: str,
        title_a: str,
        title_b: str,
        category_a: str,
        category_b: str,
        content_a: str,
        content_b: str
    ) -> Optional[SimilarityResult]:
        """执行领域聚焦的相似度分析"""
        prompt = DOMAIN_SIMILARITY_PROMPT.format(
            title_a=title_a,
            title_b=title_b,
            category_a=category_a,
            category_b=category_b,
            content_a=content_a,
            content_b=content_b
        )
        
        print(f"\n[领域相似度分析] 正在分析:")
        print(f"  文章A: {title_a[:40]}...")
        print(f"  文章B: {title_b[:40]}...")
        
        try:
            response = self._call_api(prompt)
            if response:
                result = self._parse_domain_response(response)
                if result:
                    domain_sim = result.get("domain_similarity_score", 0.0)
                    return SimilarityResult(
                        article_a_id=article_a_id,
                        article_b_id=article_b_id,
                        overall_similarity=domain_sim,
                        domain_similarity=domain_sim,
                        theme_similarity=domain_sim * 0.8,
                        event_similarity=domain_sim * 0.6,
                        keyword_overlap=domain_sim * 0.7,
                        context_consistency=domain_sim * 0.75,
                        analysis_summary=result.get("analysis", ""),
                        shared_domains=result.get("secondary_domains", []) + [result.get("primary_domain", "")],
                        related_keywords=[]
                    )
        except Exception as e:
            print(f"  [领域相似度分析失败] {e}")
        
        return None
    
    def analyze_batch(
        self,
        articles: List[Dict],
        similarity_threshold: float = None,
        domain_threshold: float = None,
        use_local_mode: bool = True,
        use_fast_mode: bool = False,
        use_domain_focus: bool = False,
        delay: float = 0.0
    ) -> Tuple[List[SimilarityResult], List[Tuple[int, int]]]:
        """
        批量分析文章之间的相似度
        
        Args:
            articles: 文章列表
            similarity_threshold: 总相似度阈值，超过此值认为文章相关
            domain_threshold: 领域相似度阈值，超过此值认为领域相关
            use_local_mode: 是否使用本地模式（默认True，不调用API，最快）
            use_fast_mode: 是否使用快速API模式
            use_domain_focus: 是否使用领域聚焦模式
            delay: API调用间隔时间（默认0秒，本地模式不需要延迟）
        
        Returns:
            (similarity_results, related_pairs) - 相似度结果列表和相关文章对索引
        """
        if similarity_threshold is None:
            similarity_threshold = self.DEFAULT_SIMILARITY_THRESHOLD
        if domain_threshold is None:
            domain_threshold = self.DEFAULT_DOMAIN_THRESHOLD
        
        n = len(articles)
        if n < 2:
            return [], []
        
        similarity_results = []
        related_pairs = []
        
        total_pairs = (n * (n - 1)) // 2
        print(f"\n{'='*60}")
        print(f"  批量相似度分析开始")
        print(f"{'='*60}")
        print(f"  文章数量: {n} 篇")
        print(f"  需分析的文章对: {total_pairs} 对")
        print(f"  相似度阈值: {similarity_threshold:.0%}")
        print(f"  领域相似度阈值: {domain_threshold:.0%}")
        
        if use_local_mode:
            mode_text = "本地模式（不调用API，最快）"
        elif use_fast_mode:
            mode_text = "快速API模式"
        elif use_domain_focus:
            mode_text = "领域聚焦模式"
        else:
            mode_text = "完整分析模式（最慢）"
        print(f"  分析模式: {mode_text}")
        print(f"{'='*60}\n")
        
        processed = 0
        for i in range(n):
            for j in range(i + 1, n):
                processed += 1
                print(f"[进度 {processed}/{total_pairs}] 分析第 {i+1} 篇与第 {j+1} 篇...")
                
                result = self.analyze_pair(
                    articles[i], 
                    articles[j], 
                    use_local_mode=use_local_mode,
                    use_fast_mode=use_fast_mode,
                    use_domain_focus=use_domain_focus
                )
                
                if result:
                    similarity_results.append(result)
                    
                    if result.meets_threshold(similarity_threshold):
                        related_pairs.append((i, j))
                        print(f"  [相关] 总相似度: {result.overall_similarity:.1%}, 领域相似度: {result.domain_similarity:.1%}")
                    elif result.meets_domain_threshold(domain_threshold):
                        print(f"  [领域相关] 领域相似度: {result.domain_similarity:.1%}")
                    else:
                        print(f"  [不相关] 总相似度: {result.overall_similarity:.1%}")
                
                if processed < total_pairs and not use_local_mode:
                    time.sleep(delay)
        
        print(f"\n{'='*60}")
        print(f"  批量相似度分析完成")
        print(f"{'='*60}")
        print(f"  成功分析: {len(similarity_results)} 对")
        print(f"  相关文章对: {len(related_pairs)} 对")
        print(f"{'='*60}\n")
        
        return similarity_results, related_pairs
    
    def find_related_articles(
        self,
        target_article: Dict,
        articles: List[Dict],
        similarity_threshold: float = None,
        domain_threshold: float = None,
        max_results: int = 10,
        use_local_mode: bool = True,
        use_fast_mode: bool = False,
        use_domain_focus: bool = False,
        delay: float = 0.0
    ) -> List[Tuple[Dict, SimilarityResult]]:
        """
        找出与目标文章相关的其他文章
        
        Args:
            target_article: 目标文章
            articles: 待比较的文章列表
            similarity_threshold: 相似度阈值
            domain_threshold: 领域相似度阈值
            max_results: 最大返回结果数
            use_local_mode: 是否使用本地模式（默认True，不调用API，最快）
            use_fast_mode: 是否使用快速API模式
            use_domain_focus: 是否使用领域聚焦模式
            delay: API调用间隔时间（默认0秒，本地模式不需要延迟）
        
        Returns:
            列表，每个元素为 (相关文章, 相似度结果) 元组，按相似度降序排列
        """
        if similarity_threshold is None:
            similarity_threshold = self.DEFAULT_SIMILARITY_THRESHOLD
        if domain_threshold is None:
            domain_threshold = self.DEFAULT_DOMAIN_THRESHOLD
        
        results = []
        
        print(f"\n{'='*60}")
        print(f"  查找相关文章")
        print(f"{'='*60}")
        print(f"  目标文章: {target_article.get('title', '未知')[:50]}...")
        print(f"  待比较文章数: {len(articles)} 篇")
        
        if use_local_mode:
            mode_text = "本地模式（不调用API，最快）"
        elif use_fast_mode:
            mode_text = "快速API模式"
        elif use_domain_focus:
            mode_text = "领域聚焦模式"
        else:
            mode_text = "完整分析模式（最慢）"
        print(f"  分析模式: {mode_text}")
        print(f"{'='*60}\n")
        
        for i, article in enumerate(articles):
            print(f"[比较 {i+1}/{len(articles)}] {article.get('title', '未知')[:40]}...")
            
            result = self.analyze_pair(
                target_article,
                article,
                use_local_mode=use_local_mode,
                use_fast_mode=use_fast_mode,
                use_domain_focus=use_domain_focus
            )
            
            if result:
                if result.meets_threshold(similarity_threshold) or result.meets_domain_threshold(domain_threshold):
                    results.append((article, result))
                    print(f"  [相关] 总相似度: {result.overall_similarity:.1%}")
            
            if i < len(articles) - 1 and not use_local_mode:
                time.sleep(delay)
        
        results.sort(key=lambda x: x[1].overall_similarity, reverse=True)
        
        print(f"\n[完成] 找到 {len(results)} 篇相关文章")
        if results:
            print(f"  最高相似度: {results[0][1].overall_similarity:.1%}")
        
        return results[:max_results]
    
    def _call_api(self, prompt: str, max_tokens: int = 300, is_fast_mode: bool = False) -> Optional[str]:
        """调用API
        
        Args:
            prompt: 提示词
            max_tokens: 最大token数，快速模式使用较小值
            is_fast_mode: 是否为快速模式（影响system提示词）
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        
        if is_fast_mode:
            system_content = "你是一个快速的JSON分析器，只输出JSON，不要其他内容。"
        else:
            system_content = "你是一位新闻内容分析专家，擅长分析文章相似度。只输出JSON，不要其他内容。"
        
        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": system_content
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.05,
            "max_tokens": max_tokens,
        }
        
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        
        last_exception = None
        for attempt in range(self.max_retries):
            try:
                print(f"  [API调用] 尝试 {attempt + 1}/{self.max_retries}...")
                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.text
            except requests.exceptions.Timeout as e:
                last_exception = e
                print(f"  [API超时] 第 {attempt + 1} 次调用超时: {e}")
                if attempt < self.max_retries - 1:
                    print(f"  [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
            except requests.exceptions.RequestException as e:
                last_exception = e
                print(f"  [API失败] 第 {attempt + 1} 次调用失败: {e}")
                if hasattr(e, 'response') and e.response:
                    print(f"  [响应内容] {e.response.text[:500]}")
                if attempt < self.max_retries - 1:
                    print(f"  [等待重试] {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
        
        print(f"  [API最终失败] 所有 {self.max_retries} 次尝试均失败")
        print(f"  [错误信息] {last_exception}")
        return None
    
    def _parse_similarity_response(self, response_text: str) -> Optional[Dict]:
        """解析相似度分析响应"""
        try:
            response_data = json.loads(response_text)
            
            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]
                
                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)
                    
                    required_fields = ["overall_similarity", "domain_similarity"]
                    if all(field in result for field in required_fields):
                        return result
                    
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
        except Exception as e:
            print(f"响应解析失败: {e}")
        
        return None
    
    def _parse_domain_response(self, response_text: str) -> Optional[Dict]:
        """解析领域相似度响应"""
        try:
            response_data = json.loads(response_text)
            
            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]
                
                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)
                    
                    required_fields = ["same_domain", "domain_similarity_score"]
                    if all(field in result for field in required_fields):
                        return result
                    
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
        except Exception as e:
            print(f"响应解析失败: {e}")
        
        return None
    
    def _parse_fast_response(self, response_text: str) -> Optional[Dict]:
        """解析快速模式响应（最简单的JSON）"""
        try:
            response_data = json.loads(response_text)
            
            if "choices" in response_data and len(response_data["choices"]) > 0:
                content = response_data["choices"][0]["message"]["content"]
                
                json_str = self._extract_json(content)
                if json_str:
                    result = json.loads(json_str)
                    
                    if "similarity" in result:
                        return result
                    
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
        except Exception as e:
            print(f"响应解析失败: {e}")
        
        return None
    
    def _extract_json(self, text: str) -> Optional[str]:
        """从文本中提取JSON字符串"""
        text = text.strip()
        
        json_start = text.find('{')
        json_end = text.rfind('}')
        
        if json_start != -1 and json_end != -1 and json_end > json_start:
            json_str = text[json_start:json_end + 1]
            return json_str
        
        return None
