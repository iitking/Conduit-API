from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_user_optional, rate_limit_dependency
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.comment import CommentCreateRequest, CommentListResponse, CommentResponse
from app.services.comments import create_comment, delete_comment, list_comments

router = APIRouter(
    prefix="/articles/{slug}/comments",
    tags=["comments"],
    dependencies=[Depends(rate_limit_dependency)],
)


@router.get("", response_model=CommentListResponse)
async def get_comments(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user_optional)],
) -> CommentListResponse:
    """List all comments for an article."""
    comments = await list_comments(db, slug, current_user)
    return CommentListResponse(comments=comments)


@router.post("", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def add_comment(
    slug: str,
    payload: CommentCreateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CommentResponse:
    """Add a comment to an article."""
    comment = await create_comment(db, current_user, slug, payload.comment)
    return CommentResponse(comment=comment)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_comment(
    slug: str,
    comment_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    """Delete a comment owned by the authenticated user."""
    await delete_comment(db, current_user, slug, comment_id)
