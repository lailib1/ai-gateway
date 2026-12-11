"""真实调用：验证路由降级与用量统计。"""

import json

import httpx

AUTH = {"Authorization": "Bearer sk-local-demo"}

with httpx.Client(timeout=120) as c:
    r = c.post(
        "http://127.0.0.1:8002/v1/chat/completions",
        headers=AUTH,
        json={
            "model": "default",
            "messages": [{"role": "user", "content": "用一句话介绍你自己"}],
            "max_tokens": 60,
        },
    )
    open("scripts/live.json", "w", encoding="utf-8").write(r.text)
    print("chat:", r.status_code)

    m = c.get("http://127.0.0.1:8002/metrics", headers=AUTH)
    open("scripts/metrics.json", "w", encoding="utf-8").write(m.text)
    print("metrics:", m.status_code)
