import time
import uuid

from fastapi import HTTPException, Request, status
from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import decode_access_token

logger = get_logger(__name__)


def _extract_identifier(request: Request) -> str:
    """Identify caller by authenticated user ID if present, otherwise client IP."""
    auth_header = request.headers.get("Authorization")
    if auth_header:
        parts = auth_header.split(" ", 1)
        if len(parts) == 2 and parts[0].lower() in {"token", "bearer"}:
            subject = decode_access_token(parts[1])
            if subject is not None:
                return f"user:{subject}"
    client_host = request.client.host if request.client else "unknown"
    return f"ip:{client_host}"


async def check_rate_limit(request: Request, redis: Redis) -> None:
    """Enforce sliding-window rate limit using Redis sorted sets."""
    settings = get_settings()
    limit = settings.RATE_LIMIT_PER_MINUTE
    window_seconds = 60
    now = time.time()
    window_start = now - window_seconds

    identifier = _extract_identifier(request)
    key = f"rate_limit:{identifier}"

    try:
        pipe = redis.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zcard(key)
        pipe.zadd(key, {f"{now}:{uuid.uuid4().hex[:8]}": now})
        pipe.expire(key, window_seconds)
        results = await pipe.execute()
        current_count = int(results[1])
    except Exception as exc:
        logger.warning("rate_limit_redis_error", error=str(exc))
        return

    if current_count >= limit:
        oldest_entries = await redis.zrange(key, 0, 0, withscores=True)
        retry_after = window_seconds
        if oldest_entries:
            oldest_ts = float(oldest_entries[0][1])
            retry_after = max(1, int(window_seconds - (now - oldest_ts)) + 1)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
