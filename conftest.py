"""测试前置：固定测试 Key、两个假提供商与路由。"""

import json
import os

os.environ["GATEWAY_API_KEYS"] = "testkey"
os.environ["PROVIDERS_JSON"] = json.dumps({
    "p1": {"base_url": "http://p1.local/v1", "api_key": "k1"},
    "p2": {"base_url": "http://p2.local/v1", "api_key": "k2"},
})
os.environ["ROUTES_JSON"] = json.dumps({
    "default": ["p1:model-a", "p2:model-b"],
    "fast": ["p2:model-b"],
})
os.environ["RATE_LIMIT_QPS"] = "100"
