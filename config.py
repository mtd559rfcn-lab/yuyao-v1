"""环境配置中心，通过 .env 文件加载，复用 e2e 项目的 env.py 模式。"""

import os
from dotenv import load_dotenv

load_dotenv()


def _get_bool(key: str, default: str = "true") -> bool:
    return os.getenv(key, default).lower() in ("true", "1", "yes", "on")


# ===== 浏览器配置 =====
HEADLESS = _get_bool("HEADLESS", "true")
SLOW_MO = int(os.getenv("SLOW_MO", "100"))
TIMEOUT = int(os.getenv("TIMEOUT", "30000"))

# ===== 目标网站 =====
BASE_URL = os.getenv("BASE_URL", "")
USERNAME = os.getenv("USERNAME", "")
PASSWORD = os.getenv("PASSWORD", "")

# ===== LLM 配置 =====
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
