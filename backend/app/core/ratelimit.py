"""基于 Redis 的滑动窗口限流器（跨进程 / 跨实例共享计数）。"""

from __future__ import annotations

import logging
import time
import uuid

from redis.asyncio import Redis, from_url
from redis.exceptions import RedisError

from app.core.config import settings

logger = logging.getLogger("teamflow.ratelimit")

# KEYS[1] 限流 key；ARGV：now(ms)、window(ms)、limit、唯一成员
_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
local count = redis.call('ZCARD', key)
if count >= limit then
    return 0
end
redis.call('ZADD', key, now, member)
redis.call('PEXPIRE', key, window)
return 1
"""


class RedisSlidingWindowLimiter:
    """用 Redis sorted set 记录窗口内每次放行的时间戳。

    分数为毫秒时间戳，成员带随机后缀避免同毫秒重复。
    检查和写入在同一段 Lua 中执行，保证多进程并发下的原子性。
    Redis 不可用时放行并记录告警（可用性优先），避免限流组件故障拖垮登录注册。
    """

    def __init__(
        self, client: Redis, limit: int, window_seconds: float, prefix: str
    ) -> None:
        self.client = client
        self.limit = limit
        self.window_ms = int(window_seconds * 1000)
        self.prefix = prefix

    async def allow(self, key: str) -> bool:
        """记录一次访问：未超限返回 True，超限返回 False。"""
        now_ms = int(time.time() * 1000)
        try:
            allowed = await self.client.eval(
                _SLIDING_WINDOW_LUA,
                1,
                f"{self.prefix}:{key}",
                now_ms,
                self.window_ms,
                self.limit,
                f"{now_ms}-{uuid.uuid4().hex}",
            )
        except RedisError:
            logger.warning("限流依赖的 Redis 不可用，本次请求按放行处理", exc_info=True)
            return True
        return bool(allowed)


redis_client: Redis = from_url(settings.redis_url)

login_ip_limiter = RedisSlidingWindowLimiter(
    redis_client,
    settings.login_ip_rate_limit,
    settings.rate_limit_window_seconds,
    "rl:login:ip",
)
login_account_limiter = RedisSlidingWindowLimiter(
    redis_client,
    settings.login_account_rate_limit,
    settings.rate_limit_window_seconds,
    "rl:login:account",
)
register_ip_limiter = RedisSlidingWindowLimiter(
    redis_client,
    settings.register_ip_rate_limit,
    settings.rate_limit_window_seconds,
    "rl:register:ip",
)


async def close_redis() -> None:
    await redis_client.aclose()
