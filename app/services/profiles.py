from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.models.user import User
from app.schemas.profile import ProfileOut
from app.tasks.notifications import send_new_follower_notification

logger = get_logger(__name__)


def build_profile_out(target: User, current_user: User | None = None) -> ProfileOut:
    """Construct a ProfileOut schema for a user."""
    following = False
    if current_user is not None:
        following = any(u.id == target.id for u in current_user.following)
    return ProfileOut(
        username=target.username,
        bio=target.bio,
        image=target.image,
        following=following,
    )


async def get_user_by_username(db: AsyncSession, username: str) -> User:
    """Fetch a user by username or raise 404."""
    user = await db.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile '{username}' not found.",
        )
    return user


async def follow_user(db: AsyncSession, current_user: User, username: str) -> ProfileOut:
    """Follow target user and enqueue a background notification."""
    target = await get_user_by_username(db, username)
    if target.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Users cannot follow themselves.",
        )

    if not any(u.id == target.id for u in current_user.following):
        current_user.following.append(target)
        await db.flush()
        try:
            send_new_follower_notification.delay(target.username, current_user.username)
        except Exception as exc:
            logger.warning("celery_enqueue_failed", task="new_follower", error=str(exc))

    return build_profile_out(target, current_user)


async def unfollow_user(db: AsyncSession, current_user: User, username: str) -> ProfileOut:
    """Unfollow target user."""
    target = await get_user_by_username(db, username)
    current_user.following = [u for u in current_user.following if u.id != target.id]
    await db.flush()
    return build_profile_out(target, current_user)
