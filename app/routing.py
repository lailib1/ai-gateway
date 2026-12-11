"""路由解析：模型别名 -> [(provider, model), ...] 优先级列表。"""

from config import ROUTES


def parse_entry(entry):
    provider, _, model = entry.partition(":")
    if not provider or not model:
        return None
    return provider, model


def resolve(model):
    if not model:
        return []
    # 别名命中
    if model in ROUTES:
        return [x for x in (parse_entry(e) for e in ROUTES[model]) if x]
    # 形如 provider/model 的直接指定
    if "/" in model:
        provider, _, upstream = model.partition("/")
        if provider:
            return [(provider, upstream)]
    # 回退到 default 路由，沿用上游模型名
    default = ROUTES.get("default", [])
    out = []
    for entry in default:
        parsed = parse_entry(entry)
        if not parsed:
            continue
        provider, upstream_model = parsed
        # 若请求指定了模型名，替换路由中的模型
        out.append((provider, model if model else upstream_model))
    return out
