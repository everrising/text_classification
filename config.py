import os
from dotenv import load_dotenv

load_dotenv()

# 新华网配置
XINHUA_BASE_URL = "https://www.xinhuanet.com"

# 默认分类列表
DEFAULT_CATEGORIES = [
    "政治", "经济", "科技", "文化", "教育",
    "体育", "娱乐", "社会", "国际", "军事"
]

# API 配置
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "deepseek")
API_KEY = os.getenv("API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "")
API_BASE_URL = os.getenv("API_BASE_URL", "")

# 各模型提供商默认配置
MODEL_CONFIGS = {
    "deepseek": {
        "default_model": "deepseek-chat",
        "default_base_url": "https://api.deepseek.com/v1",
    },
    "zhipu": {
        "default_model": "glm-4-flash",
        "default_base_url": "https://open.bigmodel.cn/api/paas/v4",
    },
    "siliconflow": {
        "default_model": "Qwen/Qwen2-7B-Instruct",
        "default_base_url": "https://api.siliconflow.cn/v1",
    },
}


def get_model_config():
    """获取模型配置"""
    provider = MODEL_PROVIDER.lower()
    config = MODEL_CONFIGS.get(provider, MODEL_CONFIGS["deepseek"])
    
    return {
        "provider": provider,
        "api_key": API_KEY,
        "model_name": MODEL_NAME or config["default_model"],
        "base_url": API_BASE_URL or config["default_base_url"],
    }
