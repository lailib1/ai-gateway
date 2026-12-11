"""用量统计：按 provider:model 累计请求、失败与 token。"""

import threading

_lock = threading.Lock()
_stats = {"requests": 0, "failures": 0, "models": {}}


def _model_key(provider, model):
    return f"{provider}:{model}"


def record(provider, model, usage=None):
    usage = usage or {}
    with _lock:
        _stats["requests"] += 1
        item = _stats["models"].setdefault(
            _model_key(provider, model),
            {"requests": 0, "failures": 0, "prompt_tokens": 0, "completion_tokens": 0},
        )
        item["requests"] += 1
        item["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
        item["completion_tokens"] += int(usage.get("completion_tokens") or 0)


def record_failure(provider, model):
    with _lock:
        _stats["failures"] += 1
        item = _stats["models"].setdefault(
            _model_key(provider, model),
            {"requests": 0, "failures": 0, "prompt_tokens": 0, "completion_tokens": 0},
        )
        item["failures"] += 1


def snapshot():
    with _lock:
        return {
            "requests": _stats["requests"],
            "failures": _stats["failures"],
            "models": {k: dict(v) for k, v in _stats["models"].items()},
        }


def reset():
    with _lock:
        _stats["requests"] = 0
        _stats["failures"] = 0
        _stats["models"].clear()
