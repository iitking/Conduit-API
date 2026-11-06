from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.profile import ProfileOut


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=1)


class CommentCreateRequest(BaseModel):
    comment: CommentCreate


class CommentOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    id: int
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    body: str
    author: ProfileOut


class CommentResponse(BaseModel):
    comment: CommentOut


class CommentListResponse(BaseModel):
    comments: list[CommentOut]
