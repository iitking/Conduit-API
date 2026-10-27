from app.db.models.article import Article, article_tags, favorites
from app.db.models.comment import Comment
from app.db.models.tag import Tag
from app.db.models.user import User, follows

__all__ = [
    "Article",
    "Comment",
    "Tag",
    "User",
    "article_tags",
    "favorites",
    "follows",
]
