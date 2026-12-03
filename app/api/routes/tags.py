from typing import Annotated

from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_redis, rate_limit_dependency
from app.db.session import get_db
from app.schemas.tag import TagsResponse
from app.services.tags import list_tags

router = APIRouter(
    prefix="/tags",
    tags=["tags"],
    dependencies=[Depends(rate_limit_dependency)],
)


@router.get("", response_model=TagsResponse)
async def get_tags(
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> TagsResponse:
    """List all tags."""
    tags = await list_tags(db, redis)
    return TagsResponse(tags=tags)
