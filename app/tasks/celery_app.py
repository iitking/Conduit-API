from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "conduit",
    broker=settings.broker_url,
    backend=settings.result_backend,
    include=["app.tasks.notifications"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=settings.ENVIRONMENT == "test",
)
