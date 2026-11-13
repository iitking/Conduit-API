import re
import uuid

from fastapi import HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.cache.redis import cache_get, cache_invalidate_pattern, cache_set
from app.db.models.article import Article
from app.db.models.tag import Tag
from app.db.models.user import User
from app.schemas.article import ArticleCreate, ArticleListResponse, ArticleOut, ArticleUpdate
from app.services.profiles import build_profile_out


def generate_slug(title: str) -> str:
    """Generate a URL-safe slug from an article title with a random suffix."""
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "article"
    suffix = uuid.uuid4().hex[:6]
    return f"{base[:240]}-{suffix}"


def build_article_out(article: Article, current_user: User | None = None) -> ArticleOut:
    """Construct an ArticleOut schema from an ORM Article."""
    favorited = False
    if current_user is not None:
        favorited = any(u.id == current_user.id for u in article.favorited_by)

    return ArticleOut(
        slug=article.slug,
        title=article.title,
        description=article.description,
        body=article.body,
        tag_list=[t.name for t in article.tags],
        created_at=article.created_at,
        updated_at=article.updated_at,
        favorited=favorited,
        favorites_count=len(article.favorited_by),
        author=build_profile_out(article.author, current_user),
    )


async def _get_or_create_tags(db: AsyncSession, tag_names: list[str]) -> list[Tag]:
    """Fetch existing Tag rows or create missing ones, deduplicated."""
    unique_names = list(dict.fromkeys(name.strip() for name in tag_names if name.strip()))
    if not unique_names:
        return []

    existing = list((await db.scalars(select(Tag).where(Tag.name.in_(unique_names)))).all())
    existing_map = {t.name: t for t in existing}

    tags: list[Tag] = []
    for name in unique_names:
        tag = existing_map.get(name)
        if tag is None:
            tag = Tag(name=name)
            db.add(tag)
            await db.flush()
        tags.append(tag)
    return tags


async def get_article_by_slug(db: AsyncSession, slug: str) -> Article:
    """Fetch an article by slug or raise 404."""
    article = await db.scalar(
        select(Article)
        .options(
            selectinload(Article.author),
            selectinload(Article.tags),
            selectinload(Article.favorited_by),
        )
        .where(Article.slug == slug)
    )
    if article is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article '{slug}' not found.",
        )
    return article


async def _invalidate_article_caches(redis: Redis) -> None:
    """Invalidate cached article lists and tag lists."""
    await cache_invalidate_pattern(redis, "articles:*")
    await cache_invalidate_pattern(redis, "tags:*")


async def list_articles(
    db: AsyncSession,
    redis: Redis,
    current_user: User | None = None,
    tag: str | None = None,
    author: str | None = None,
    favorited: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> ArticleListResponse:
    """List articles with optional filtering, pagination, and Redis caching."""
    user_scope = str(current_user.id) if current_user else "anon"
    cache_key = f"articles:list:{user_scope}:{tag}:{author}:{favorited}:{limit}:{offset}"

    cached = await cache_get(redis, cache_key)
    if cached is not None:
        return ArticleListResponse.model_validate(cached)

    stmt = select(Article)
    count_stmt = select(func.count(Article.id))

    if tag:
        stmt = stmt.where(Article.tags.any(Tag.name == tag))
        count_stmt = count_stmt.where(Article.tags.any(Tag.name == tag))

    if author:
        stmt = stmt.where(Article.author.has(User.username == author))
        count_stmt = count_stmt.where(Article.author.has(User.username == author))

    if favorited:
        stmt = stmt.where(Article.favorited_by.any(User.username == favorited))
        count_stmt = count_stmt.where(Article.favorited_by.any(User.username == favorited))

    total = int((await db.scalar(count_stmt)) or 0)
    rows = list(
        (
            await db.scalars(
                stmt.order_by(desc(Article.created_at), desc(Article.id))
                .offset(offset)
                .limit(limit)
            )
        ).all()
    )

    response = ArticleListResponse(
        articles=[build_article_out(article, current_user) for article in rows],
        articles_count=total,
    )
    await cache_set(redis, cache_key, response.model_dump(by_alias=True, mode="json"))
    return response


async def get_feed(
    db: AsyncSession,
    current_user: User,
    limit: int = 20,
    offset: int = 0,
) -> ArticleListResponse:
    """Return articles written by users followed by current_user."""
    followed_ids = [u.id for u in current_user.following]
    if not followed_ids:
        return ArticleListResponse(articles=[], articles_count=0)

    stmt = select(Article).where(Article.author_id.in_(followed_ids))
    count_stmt = select(func.count(Article.id)).where(Article.author_id.in_(followed_ids))

    total = int((await db.scalar(count_stmt)) or 0)
    rows = list(
        (
            await db.scalars(
                stmt.order_by(desc(Article.created_at), desc(Article.id))
                .offset(offset)
                .limit(limit)
            )
        ).all()
    )

    return ArticleListResponse(
        articles=[build_article_out(article, current_user) for article in rows],
        articles_count=total,
    )


async def create_article(
    db: AsyncSession,
    redis: Redis,
    current_user: User,
    payload: ArticleCreate,
) -> ArticleOut:
    """Create a new article and invalidate caches."""
    tags = await _get_or_create_tags(db, payload.tag_list)
    article = Article(
        slug=generate_slug(payload.title),
        title=payload.title,
        description=payload.description,
        body=payload.body,
        author_id=current_user.id,
        tags=tags,
    )
    db.add(article)
    await db.flush()
    await db.refresh(article, attribute_names=["author", "tags", "favorited_by"])
    await _invalidate_article_caches(redis)
    return build_article_out(article, current_user)


async def update_article(
    db: AsyncSession,
    redis: Redis,
    current_user: User,
    slug: str,
    payload: ArticleUpdate,
) -> ArticleOut:
    """Update an existing article if owned by current_user."""
    article = await get_article_by_slug(db, slug)
    if article.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to edit this article.",
        )

    if payload.title is not None and payload.title != article.title:
        article.title = payload.title
        article.slug = generate_slug(payload.title)
    if payload.description is not None:
        article.description = payload.description
    if payload.body is not None:
        article.body = payload.body

    await db.flush()
    await db.refresh(article)
    await _invalidate_article_caches(redis)
    return build_article_out(article, current_user)


async def delete_article(
    db: AsyncSession,
    redis: Redis,
    current_user: User,
    slug: str,
) -> None:
    """Delete an article if owned by current_user."""
    article = await get_article_by_slug(db, slug)
    if article.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this article.",
        )

    await db.delete(article)
    await db.flush()
    await _invalidate_article_caches(redis)


async def favorite_article(
    db: AsyncSession,
    redis: Redis,
    current_user: User,
    slug: str,
) -> ArticleOut:
    """Add current_user to article favorites."""
    article = await get_article_by_slug(db, slug)
    if not any(u.id == current_user.id for u in article.favorited_by):
        article.favorited_by.append(current_user)
        await db.flush()
        await db.refresh(article)
        await _invalidate_article_caches(redis)
    return build_article_out(article, current_user)


async def unfavorite_article(
    db: AsyncSession,
    redis: Redis,
    current_user: User,
    slug: str,
) -> ArticleOut:
    """Remove current_user from article favorites."""
    article = await get_article_by_slug(db, slug)
    article.favorited_by = [u for u in article.favorited_by if u.id != current_user.id]
    await db.flush()
    await db.refresh(article)
    await _invalidate_article_caches(redis)
    return build_article_out(article, current_user)
