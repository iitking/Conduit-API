from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_user,
    get_current_user_optional,
    get_redis,
    rate_limit_dependency,
)
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.article import (
    ArticleCreateRequest,
    ArticleListResponse,
    ArticleResponse,
    ArticleUpdateRequest,
)
from app.services.articles import (
    build_article_out,
    create_article,
    delete_article,
    favorite_article,
    get_article_by_slug,
    get_feed,
    list_articles,
    unfavorite_article,
    update_article,
)

router = APIRouter(
    prefix="/articles",
    tags=["articles"],
    dependencies=[Depends(rate_limit_dependency)],
)


@router.get("", response_model=ArticleListResponse)
async def list_all_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User | None, Depends(get_current_user_optional)],
    tag: str | None = None,
    author: str | None = None,
    favorited: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ArticleListResponse:
    """List articles with optional tag, author, and favorited filters."""
    return await list_articles(
        db=db,
        redis=redis,
        current_user=current_user,
        tag=tag,
        author=author,
        favorited=favorited,
        limit=limit,
        offset=offset,
    )


@router.get("/feed", response_model=ArticleListResponse)
async def articles_feed(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ArticleListResponse:
    """Get recent articles from followed authors."""
    return await get_feed(db=db, current_user=current_user, limit=limit, offset=offset)


@router.post("", response_model=ArticleResponse, status_code=status.HTTP_201_CREATED)
async def create_new_article(
    payload: ArticleCreateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ArticleResponse:
    """Create a new article."""
    article = await create_article(db, redis, current_user, payload.article)
    return ArticleResponse(article=article)


@router.get("/{slug}", response_model=ArticleResponse)
async def get_single_article(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user_optional)],
) -> ArticleResponse:
    """Get a single article by slug."""
    article = await get_article_by_slug(db, slug)
    return ArticleResponse(article=build_article_out(article, current_user))


@router.put("/{slug}", response_model=ArticleResponse)
async def update_existing_article(
    slug: str,
    payload: ArticleUpdateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ArticleResponse:
    """Update an article owned by the authenticated user."""
    article = await update_article(db, redis, current_user, slug, payload.article)
    return ArticleResponse(article=article)


@router.delete("/{slug}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_article(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    """Delete an article owned by the authenticated user."""
    await delete_article(db, redis, current_user, slug)


@router.post("/{slug}/favorite", response_model=ArticleResponse)
async def favorite(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ArticleResponse:
    """Favorite an article."""
    article = await favorite_article(db, redis, current_user, slug)
    return ArticleResponse(article=article)


@router.delete("/{slug}/favorite", response_model=ArticleResponse)
async def unfavorite(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ArticleResponse:
    """Unfavorite an article."""
    article = await unfavorite_article(db, redis, current_user, slug)
    return ArticleResponse(article=article)
