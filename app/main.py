"""AI Gateway：OpenAI 兼容入口，多提供商路由、失败降级、限流与用量统计。"""

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app import ratelimit, upstream, usage
from app.routing import resolve
from config import GATEWAY_API_KEYS, ROUTES

app = FastAPI(title="AI Gateway", version="0.1.0")


async def authorize(request: Request):
    if not GATEWAY_API_KEYS:
        return "anonymous"
    auth = request.headers.get("authorization", "")
    key = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
    if key not in GATEWAY_API_KEYS:
        raise HTTPException(status_code=401, detail="invalid api key")
    return key


@app.get("/health")
def health():
    return {"status": "ok", "routes": list(ROUTES.keys())}


@app.get("/v1/models")
def list_models():
    return {
        "object": "list",
        "data": [{"id": alias, "object": "model", "owned_by": "gateway"} for alias in ROUTES],
    }


@app.get("/metrics")
def metrics(_key=Depends(authorize)):
    return usage.snapshot()


@app.post("/v1/chat/completions")
async def chat(request: Request, key=Depends(authorize)):
    if not ratelimit.allow(key):
        raise HTTPException(status_code=429, detail="rate limit exceeded")

    body = await request.json()
    model = body.get("model") or "default"
    candidates = resolve(model)
    if not candidates:
        raise HTTPException(status_code=404, detail=f"unknown model: {model}")

    if body.get("stream"):
        last_err = None
        for provider, upstream_model in candidates:
            payload = {**body, "model": upstream_model}
            try:
                client, resp = upstream.open_stream(provider, payload)
            except Exception as e:
                last_err = f"{provider}: {e}"
                usage.record_failure(provider, upstream_model)
                continue
            if resp.status_code >= 400:
                try:
                    last_err = f"{provider} {resp.status_code}: {resp.read()[:300]}"
                finally:
                    resp.close()
                    client.close()
                usage.record_failure(provider, upstream_model)
                continue
            usage.record(provider, upstream_model)

            def gen(resp=resp, client=client):
                try:
                    for chunk in resp.iter_raw():
                        yield chunk
                finally:
                    resp.close()
                    client.close()

            return StreamingResponse(gen(), media_type="text/event-stream")
        raise HTTPException(status_code=502, detail=f"all providers failed: {last_err}")

    last_err = None
    for provider, upstream_model in candidates:
        payload = {**body, "model": upstream_model}
        try:
            status, data = upstream.call_provider(provider, payload)
        except Exception as e:
            last_err = f"{provider}: {e}"
            usage.record_failure(provider, upstream_model)
            continue
        if status < 400:
            usage.record(provider, upstream_model, data.get("usage"))
            return JSONResponse(data, status_code=status)
        last_err = f"{provider} {status}: {str(data)[:300]}"
        usage.record_failure(provider, upstream_model)

    raise HTTPException(status_code=502, detail=f"all providers failed: {last_err}")
