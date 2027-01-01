import json
from typing import Optional
from backend.app.core.config import settings

_redis = None


async def get_redis():
    global _redis
    if _redis is not None:
        return _redis
    if not settings.redis_url:
        return None
    try:
        import redis.asyncio as aioredis
        _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
        await _redis.ping()
        return _redis
    except Exception:
        _redis = None
        return None


async def cache_get(key: str) -> Optional[dict]:
    r = await get_redis()
    if not r:
        return None
    try:
        val = await r.get(f"imagecraft:{key}")
        return json.loads(val) if val else None
    except Exception:
        return None


async def cache_set(key: str, value: dict, ttl: int = 300):
    r = await get_redis()
    if not r:
        return
    try:
        await r.set(f"imagecraft:{key}", json.dumps(value), ex=ttl)
    except Exception:
        pass


async def cache_delete(key: str):
    r = await get_redis()
    if not r:
        return
    try:
        await r.delete(f"imagecraft:{key}")
    except Exception:
        pass
