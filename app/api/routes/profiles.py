from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_user_optional, rate_limit_dependency
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.profile import ProfileResponse
from app.services.profiles import (
    build_profile_out,
    follow_user,
    get_user_by_username,
    unfollow_user,
)

router = APIRouter(
    prefix="/profiles",
    tags=["profiles"],
    dependencies=[Depends(rate_limit_dependency)],
)


@router.get("/{username}", response_model=ProfileResponse)
async def get_profile(
    username: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user_optional)],
) -> ProfileResponse:
    """Get a user's public profile."""
    target = await get_user_by_username(db, username)
    return ProfileResponse(profile=build_profile_out(target, current_user))


@router.post("/{username}/follow", response_model=ProfileResponse)
async def follow_profile(
    username: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProfileResponse:
    """Follow a user."""
    profile = await follow_user(db, current_user, username)
    return ProfileResponse(profile=profile)


@router.delete("/{username}/follow", response_model=ProfileResponse)
async def unfollow_profile(
    username: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProfileResponse:
    """Unfollow a user."""
    profile = await unfollow_user(db, current_user, username)
    return ProfileResponse(profile=profile)
