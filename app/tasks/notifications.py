from app.core.logging import get_logger
from app.tasks.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(name="notifications.new_follower")
def send_new_follower_notification(
    followed_username: str,
    follower_username: str,
) -> dict[str, str]:
    """Dispatch a notification when a user gains a new follower."""
    logger.info(
        "notification_new_follower",
        followed_username=followed_username,
        follower_username=follower_username,
    )
    return {
        "status": "sent",
        "type": "new_follower",
        "recipient": followed_username,
        "actor": follower_username,
    }


@celery_app.task(name="notifications.new_comment")
def send_new_comment_notification(
    author_username: str,
    commenter_username: str,
    article_slug: str,
) -> dict[str, str]:
    """Dispatch a notification when an article receives a new comment."""
    logger.info(
        "notification_new_comment",
        author_username=author_username,
        commenter_username=commenter_username,
        article_slug=article_slug,
    )
    return {
        "status": "sent",
        "type": "new_comment",
        "recipient": author_username,
        "actor": commenter_username,
        "article_slug": article_slug,
    }
