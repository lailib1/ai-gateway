"""上游调用：把请求转发到任意 OpenAI 兼容端点。"""

import httpx

from config import PROVIDERS, REQUEST_TIMEOUT


def _cfg(provider):
    cfg = PROVIDERS.get(provider)
    if not cfg:
        raise KeyError(f"未知的提供商: {provider}")
    return cfg


def call_provider(provider, payload):
    """同步调用，返回 (status_code, json)。"""
    cfg = _cfg(provider)
    url = cfg["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {cfg['api_key']}", "Content-Type": "application/json"}
    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        resp = client.post(url, json=payload, headers=headers)
        try:
            data = resp.json()
        except Exception:
            data = {"error": {"message": resp.text[:500]}}
        return resp.status_code, data


def open_stream(provider, payload):
    """流式调用，返回 (client, response)，调用方负责关闭。"""
    cfg = _cfg(provider)
    url = cfg["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {cfg['api_key']}", "Content-Type": "application/json"}
    client = httpx.Client(timeout=REQUEST_TIMEOUT)
    request = client.build_request("POST", url, json=payload, headers=headers)
    response = client.send(request, stream=True)
    return client, response
