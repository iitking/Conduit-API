from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, rate_limit_dependency
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.user import (
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    UserUpdateRequest,
)
from app.services.users import authenticate_user, build_user_out, register_user, update_user

router = APIRouter(tags=["users"], dependencies=[Depends(rate_limit_dependency)])


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    """Register a new user."""
    user_out = await register_user(db, payload.user)
    return UserResponse(user=user_out)


@router.post("/users/login", response_model=UserResponse)
async def login(
    payload: UserLoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    """Authenticate an existing user and return a JWT token."""
    user_out = await authenticate_user(db, payload.user)
    return UserResponse(user=user_out)


@router.get("/user", response_model=UserResponse)
async def current_user(
    user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    """Return the currently authenticated user."""
    return UserResponse(user=build_user_out(user))


@router.put("/user", response_model=UserResponse)
async def update_current_user(
    payload: UserUpdateRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserResponse:
    """Update the currently authenticated user."""
    user_out = await update_user(db, user, payload.user)
    return UserResponse(user=user_out)
