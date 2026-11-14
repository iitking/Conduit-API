from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis import cache_get, cache_set
from app.db.models.tag import Tag

TAGS_CACHE_KEY = "tags:all"


async def list_tags(db: AsyncSession, redis: Redis) -> list[str]:
    """Return all unique tag names, using Redis cache when available."""
    cached = await cache_get(redis, TAGS_CACHE_KEY)
    if isinstance(cached, list):
        return [str(t) for t in cached]

    rows = list((await db.scalars(select(Tag.name).order_by(Tag.name))).all())
    await cache_set(redis, TAGS_CACHE_KEY, rows)
    return rows
