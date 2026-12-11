from fastapi.testclient import TestClient

from app import ratelimit, usage
from app import upstream
from app.main import app

client = TestClient(app)
AUTH = {"Authorization": "Bearer testkey"}
BODY = {"model": "default", "messages": [{"role": "user", "content": "hi"}]}


def setup_function():
    usage.reset()
    ratelimit.reset()


def test_auth_required():
    r = client.post("/v1/chat/completions", json=BODY)
    assert r.status_code == 401


def test_unknown_model_passthrough_default_route(monkeypatch):
    seen = {}

    def fake_call(provider, payload):
        seen["provider"] = provider
        seen["model"] = payload["model"]
        return 200, {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(upstream, "call_provider", fake_call)
    r = client.post("/v1/chat/completions", json={"model": "nope", "messages": []}, headers=AUTH)
    assert r.status_code == 200
    # 未命中别名时，按 default 路由透传模型名到首选提供商
    assert seen == {"provider": "p1", "model": "nope"}


def test_fallback_to_second_provider(monkeypatch):
    calls = []

    def fake_call(provider, payload):
        calls.append(provider)
        if provider == "p1":
            return 500, {"error": "boom"}
        return 200, {
            "id": "x",
            "choices": [{"message": {"content": "ok"}}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 3},
        }

    monkeypatch.setattr(upstream, "call_provider", fake_call)
    r = client.post("/v1/chat/completions", json=BODY, headers=AUTH)
    assert r.status_code == 200
    assert r.json()["choices"][0]["message"]["content"] == "ok"
    assert calls == ["p1", "p2"]
    m = usage.snapshot()
    assert m["failures"] == 1
    assert m["requests"] == 1
    assert m["models"]["p2:model-b"]["completion_tokens"] == 3


def test_fallback_on_exception(monkeypatch):
    def fake_call(provider, payload):
        if provider == "p1":
            raise RuntimeError("connect timeout")
        return 200, {"choices": [{"message": {"content": "recovered"}}]}

    monkeypatch.setattr(upstream, "call_provider", fake_call)
    r = client.post("/v1/chat/completions", json=BODY, headers=AUTH)
    assert r.status_code == 200
    assert r.json()["choices"][0]["message"]["content"] == "recovered"


def test_direct_provider_model(monkeypatch):
    seen = {}

    def fake_call(provider, payload):
        seen["provider"] = provider
        seen["model"] = payload["model"]
        return 200, {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(upstream, "call_provider", fake_call)
    r = client.post(
        "/v1/chat/completions",
        json={"model": "p2/custom-model", "messages": []},
        headers=AUTH,
    )
    assert r.status_code == 200
    assert seen == {"provider": "p2", "model": "custom-model"}


def test_metrics_endpoint(monkeypatch):
    def fake_call(provider, payload):
        return 200, {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(upstream, "call_provider", fake_call)
    client.post("/v1/chat/completions", json=BODY, headers=AUTH)
    r = client.get("/metrics", headers=AUTH)
    assert r.status_code == 200
    assert r.json()["requests"] == 1
