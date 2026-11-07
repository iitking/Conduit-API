import json
from typing import Any

from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client: Redis | None = None


def get_redis_client() -> Redis:
    """Return a shared async Redis client instance."""
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = Redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def close_redis_client() -> None:
    """Close the shared async Redis client on shutdown."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


async def cache_get(redis: Redis, key: str) -> Any | None:
    """Fetch and deserialize JSON value from Redis cache."""
    try:
        raw = await redis.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception as exc:
        logger.warning("cache_get_failed", key=key, error=str(exc))
        return None


async def cache_set(redis: Redis, key: str, value: Any, ttl: int | None = None) -> None:
    """Serialize and store a value in Redis cache with TTL."""
    settings = get_settings()
    ttl_seconds = ttl if ttl is not None else settings.CACHE_TTL_SECONDS
    try:
        await redis.set(key, json.dumps(value, default=str), ex=ttl_seconds)
    except Exception as exc:
        logger.warning("cache_set_failed", key=key, error=str(exc))


async def cache_invalidate_pattern(redis: Redis, pattern: str) -> None:
    """Delete all keys matching the given pattern."""
    try:
        keys: list[str] = []
        async for key in redis.scan_iter(match=pattern):
            keys.append(key)
        if keys:
            await redis.delete(*keys)
    except Exception as exc:
        logger.warning("cache_invalidate_failed", pattern=pattern, error=str(exc))
