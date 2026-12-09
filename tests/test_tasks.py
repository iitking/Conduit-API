from app.tasks.notifications import (
    send_new_comment_notification,
    send_new_follower_notification,
)


def test_notification_tasks() -> None:
    follower_result = send_new_follower_notification("alice", "bob")
    assert follower_result == {
        "status": "sent",
        "type": "new_follower",
        "recipient": "alice",
        "actor": "bob",
    }

    comment_result = send_new_comment_notification("alice", "bob", "my-article-123")
    assert comment_result == {
        "status": "sent",
        "type": "new_comment",
        "recipient": "alice",
        "actor": "bob",
        "article_slug": "my-article-123",
    }
