from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.models.comment import Comment
from app.db.models.user import User
from app.schemas.comment import CommentCreate, CommentOut
from app.services.articles import get_article_by_slug
from app.services.profiles import build_profile_out
from app.tasks.notifications import send_new_comment_notification

logger = get_logger(__name__)


def build_comment_out(comment: Comment, current_user: User | None = None) -> CommentOut:
    """Construct a CommentOut schema from an ORM Comment."""
    return CommentOut(
        id=comment.id,
        created_at=comment.created_at,
        updated_at=comment.updated_at,
        body=comment.body,
        author=build_profile_out(comment.author, current_user),
    )


async def list_comments(
    db: AsyncSession,
    slug: str,
    current_user: User | None = None,
) -> list[CommentOut]:
    """List comments for an article ordered newest first."""
    article = await get_article_by_slug(db, slug)
    rows = list(
        (
            await db.scalars(
                select(Comment)
                .where(Comment.article_id == article.id)
                .order_by(desc(Comment.created_at), desc(Comment.id))
            )
        ).all()
    )
    return [build_comment_out(c, current_user) for c in rows]


async def create_comment(
    db: AsyncSession,
    current_user: User,
    slug: str,
    payload: CommentCreate,
) -> CommentOut:
    """Add a comment to an article and enqueue a notification."""
    article = await get_article_by_slug(db, slug)
    comment = Comment(
        body=payload.body,
        author_id=current_user.id,
        article_id=article.id,
    )
    db.add(comment)
    await db.flush()
    await db.refresh(comment, attribute_names=["author"])

    if article.author_id != current_user.id:
        try:
            send_new_comment_notification.delay(
                article.author.username,
                current_user.username,
                article.slug,
            )
        except Exception as exc:
            logger.warning("celery_enqueue_failed", task="new_comment", error=str(exc))

    return build_comment_out(comment, current_user)


async def delete_comment(
    db: AsyncSession,
    current_user: User,
    slug: str,
    comment_id: int,
) -> None:
    """Delete a comment if owned by current_user."""
    article = await get_article_by_slug(db, slug)
    comment = await db.scalar(
        select(Comment).where(
            Comment.id == comment_id,
            Comment.article_id == article.id,
        )
    )
    if comment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Comment '{comment_id}' not found.",
        )
    if comment.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this comment.",
        )

    await db.delete(comment)
    await db.flush()
