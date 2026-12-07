from httpx import AsyncClient

from tests.conftest import register_and_login


async def test_comments_lifecycle(client: AsyncClient) -> None:
    alice_headers = await register_and_login(client, "alice", "alice@example.com")
    bob_headers = await register_and_login(client, "bob", "bob@example.com")

    art = await client.post(
        "/api/articles",
        json={
            "article": {
                "title": "Commentable Article",
                "description": "Desc",
                "body": "Body",
            }
        },
        headers=alice_headers,
    )
    slug = art.json()["article"]["slug"]

    # Bob adds a comment
    add_resp = await client.post(
        f"/api/articles/{slug}/comments",
        json={"comment": {"body": "Great post!"}},
        headers=bob_headers,
    )
    assert add_resp.status_code == 201
    comment_id = add_resp.json()["comment"]["id"]
    assert add_resp.json()["comment"]["body"] == "Great post!"
    assert add_resp.json()["comment"]["author"]["username"] == "bob"

    # List comments
    list_resp = await client.get(f"/api/articles/{slug}/comments")
    assert list_resp.status_code == 200
    assert len(list_resp.json()["comments"]) == 1

    # Alice cannot delete Bob's comment
    forbidden = await client.delete(
        f"/api/articles/{slug}/comments/{comment_id}",
        headers=alice_headers,
    )
    assert forbidden.status_code == 403

    # Bob deletes his own comment
    del_resp = await client.delete(
        f"/api/articles/{slug}/comments/{comment_id}",
        headers=bob_headers,
    )
    assert del_resp.status_code == 204

    # Deleting nonexistent comment returns 404
    missing_del = await client.delete(
        f"/api/articles/{slug}/comments/99999",
        headers=bob_headers,
    )
    assert missing_del.status_code == 404
