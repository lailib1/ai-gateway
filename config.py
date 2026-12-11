"""网关配置：客户端 Key、上游提供商、路由表、限流与超时。"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def _json(env, default):
    try:
        return json.loads(os.getenv(env, json.dumps(default)))
    except Exception:
        return default


GATEWAY_API_KEYS = [k.strip() for k in os.getenv("GATEWAY_API_KEYS", "").split(",") if k.strip()]
PROVIDERS = _json("PROVIDERS_JSON", {})
ROUTES = _json("ROUTES_JSON", {})
RATE_LIMIT_QPS = float(os.getenv("RATE_LIMIT_QPS", "5"))
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "120"))
