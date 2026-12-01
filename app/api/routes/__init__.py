from fastapi import APIRouter

from app.api.routes import articles, comments, profiles, tags, users

api_router = APIRouter(prefix="/api")
api_router.include_router(users.router)
api_router.include_router(profiles.router)
api_router.include_router(articles.router)
api_router.include_router(comments.router)
api_router.include_router(tags.router)
