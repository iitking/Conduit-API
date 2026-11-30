from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.cache.redis import get_redis_client
from app.core.rate_limit import check_rate_limit
from app.core.security import decode_access_token
from app.db.models.user import User
from app.db.session import get_db


def get_redis() -> Redis:
    """FastAPI dependency returning the shared async Redis client."""
    return get_redis_client()


async def rate_limit_dependency(
    request: Request,
    redis: Annotated[Redis, Depends(get_redis)],
) -> None:
    """Enforce sliding-window rate limiting on incoming requests."""
    await check_rate_limit(request, redis)


def _parse_auth_header(authorization: str | None) -> str | None:
    """Extract JWT token from 'Token <jwt>' or 'Bearer <jwt>' header."""
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2:
        return None
    scheme, token = parts
    if scheme.lower() not in {"token", "bearer"}:
        return None
    return token.strip() or None


async def get_current_user_optional(
    db: Annotated[AsyncSession, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> User | None:
    """Return the authenticated User if a valid token is provided, else None."""
    token = _parse_auth_header(authorization)
    if token is None:
        return None

    subject = decode_access_token(token)
    if subject is None:
        return None

    try:
        user_id = int(subject)
    except ValueError:
        return None

    return await db.scalar(
        select(User).options(selectinload(User.following)).where(User.id == user_id)
    )


async def get_current_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    """Require a valid JWT token and return the authenticated User."""
    token = _parse_auth_header(authorization)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )

    subject = decode_access_token(token)
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    try:
        user_id = int(subject)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token subject.",
        ) from exc

    user = await db.scalar(
        select(User).options(selectinload(User.following)).where(User.id == user_id)
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )
    return user
