"""客户端限流：每 Key 一个令牌桶。"""

import time

from config import RATE_LIMIT_QPS


class TokenBucket:
    def __init__(self, rate, burst=None):
        self.rate = rate
        self.capacity = burst or max(1.0, rate)
        self.tokens = self.capacity
        self.updated = time.monotonic()

    def allow(self):
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False


_buckets = {}


def allow(key):
    bucket = _buckets.get(key)
    if bucket is None:
        bucket = _buckets[key] = TokenBucket(RATE_LIMIT_QPS)
    return bucket.allow()


def reset():
    _buckets.clear()
