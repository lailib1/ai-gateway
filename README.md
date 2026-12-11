# AI Gateway（OpenAI 兼容）

轻量自研 LLM 网关：统一多提供商接入、按别名路由、失败自动降级、客户端限流与用量统计。
业务方零改造——仍然用 OpenAI SDK / 兼容客户端，把 `base_url` 指向网关即可。

## 特性

- **OpenAI 兼容**：`POST /v1/chat/completions`（支持非流式与 SSE 流式透传）
- **路由**：模型别名映射到 `provider:model` 优先级链，失败/超时自动降级到下一个
- **多提供商**：DeepSeek / 硅基流动 / 通义 等任意 OpenAI 兼容端点（配置驱动）
- **鉴权与限流**：客户端 Key 鉴权；每 Key 令牌桶限流（QPS 可配）
- **用量统计**：`/metrics` 返回请求数、失败数与各模型 token 消耗
- **流式透传**：`stream=true` 时原样转发上游 SSE

## 架构

```mermaid
flowchart LR
    C[业务方 OpenAI SDK] -->|Bearer 客户端Key| G[FastAPI 网关]
    G --> A[鉴权]
    A --> R[限流 令牌桶]
    R --> T[路由解析<br/>别名 → provider:model 列表]
    T --> P1[provider A]
    T -->|失败降级| P2[provider B]
    P1 & P2 --> U[用量统计 /metrics]
```

## 配置

见 `.env.example`：

```json
PROVIDERS_JSON={"siliconflow":{"base_url":"https://api.siliconflow.cn/v1","api_key":"sk-..."}}
ROUTES_JSON={"default":["siliconflow:deepseek-ai/DeepSeek-V4.1-Flash"],"fast":["siliconflow:Qwen/Qwen3.5-9B"]}
```

## 运行

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
cp .env.example .env    # 填入客户端 Key、上游 Key 与路由
uvicorn app.main:app --port 8002
```

或 Docker：

```bash
docker compose up -d --build   # http://127.0.0.1:8002
```

## 使用示例

```bash
curl http://127.0.0.1:8002/v1/chat/completions \
  -H "Authorization: Bearer sk-local-demo" \
  -H "Content-Type: application/json" \
  -d '{"model":"default","messages":[{"role":"user","content":"你好"}]}'
```

## API

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/v1/chat/completions` | OpenAI 兼容对话（支持 stream） |
| GET | `/v1/models` | 路由别名列表 |
| GET | `/metrics` | 用量统计（需鉴权） |
| GET | `/health` | 健康检查 |

## 技术栈

Python · FastAPI · httpx · 令牌桶限流 · Docker
