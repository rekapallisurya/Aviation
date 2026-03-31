"""Redis caching layer with async support."""
import json
import hashlib
from typing import Optional, Any
from functools import wraps

import redis.asyncio as redis

from backend.common.config import get_settings

settings = get_settings()

_redis_pool: Optional[redis.Redis] = None


async def get_redis() -> redis.Redis:
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_pool


async def close_redis():
    global _redis_pool
    if _redis_pool:
        await _redis_pool.close()
        _redis_pool = None


async def cache_get(key: str) -> Optional[Any]:
    r = await get_redis()
    value = await r.get(key)
    if value:
        return json.loads(value)
    return None


async def cache_set(key: str, value: Any, ttl: int = None):
    r = await get_redis()
    ttl = ttl or settings.redis_ttl_seconds
    await r.setex(key, ttl, json.dumps(value, default=str))


async def cache_delete(key: str):
    r = await get_redis()
    await r.delete(key)


async def cache_invalidate_pattern(pattern: str):
    r = await get_redis()
    async for key in r.scan_iter(match=pattern):
        await r.delete(key)


def cached(prefix: str, ttl: int = None):
    """Decorator for caching async function results."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Build cache key from function name and arguments
            key_data = f"{prefix}:{func.__name__}:{str(args)}:{str(sorted(kwargs.items()))}"
            cache_key = f"cache:{prefix}:{hashlib.md5(key_data.encode()).hexdigest()}"
            
            result = await cache_get(cache_key)
            if result is not None:
                return result
            
            result = await func(*args, **kwargs)
            await cache_set(cache_key, result, ttl)
            return result
        return wrapper
    return decorator
