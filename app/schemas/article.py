from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.profile import ProfileOut


class ArticleCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1, max_length=500)
    body: str = Field(..., min_length=1)
    tag_list: list[str] = Field(default_factory=list, alias="tagList")


class ArticleCreateRequest(BaseModel):
    article: ArticleCreate


class ArticleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, min_length=1, max_length=500)
    body: str | None = Field(default=None, min_length=1)


class ArticleUpdateRequest(BaseModel):
    article: ArticleUpdate


class ArticleOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    slug: str
    title: str
    description: str
    body: str
    tag_list: list[str] = Field(alias="tagList")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    favorited: bool = False
    favorites_count: int = Field(default=0, alias="favoritesCount")
    author: ProfileOut


class ArticleResponse(BaseModel):
    article: ArticleOut


class ArticleListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    articles: list[ArticleOut]
    articles_count: int = Field(alias="articlesCount")
