from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.db.models.user import User
from app.schemas.user import UserLogin, UserOut, UserRegister, UserUpdate


def build_user_out(user: User, token: str | None = None) -> UserOut:
    """Construct a UserOut schema with a fresh or existing JWT token."""
    return UserOut(
        email=user.email,
        token=token or create_access_token(user.id),
        username=user.username,
        bio=user.bio,
        image=user.image,
    )


async def register_user(db: AsyncSession, payload: UserRegister) -> UserOut:
    """Create a new user account."""
    existing_email = await db.scalar(select(User).where(User.email == payload.email))
    if existing_email is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Email is already registered.",
        )

    existing_username = await db.scalar(select(User).where(User.username == payload.username))
    if existing_username is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Username is already taken.",
        )

    user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return build_user_out(user)


async def authenticate_user(db: AsyncSession, payload: UserLogin) -> UserOut:
    """Verify credentials and return user with JWT token."""
    user = await db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    return build_user_out(user)


async def update_user(db: AsyncSession, user: User, payload: UserUpdate) -> UserOut:
    """Update fields on the authenticated user."""
    if payload.email is not None and payload.email != user.email:
        conflict = await db.scalar(select(User).where(User.email == payload.email))
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Email is already registered.",
            )
        user.email = payload.email

    if payload.username is not None and payload.username != user.username:
        conflict = await db.scalar(select(User).where(User.username == payload.username))
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Username is already taken.",
            )
        user.username = payload.username

    if payload.password is not None:
        user.hashed_password = hash_password(payload.password)

    if payload.bio is not None:
        user.bio = payload.bio

    if payload.image is not None:
        user.image = payload.image

    await db.flush()
    await db.refresh(user)
    return build_user_out(user)
