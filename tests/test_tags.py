from httpx import AsyncClient

from tests.conftest import register_and_login


async def test_tags_endpoint(client: AsyncClient) -> None:
    headers = await register_and_login(client, "alice", "alice@example.com")
    await client.post(
        "/api/articles",
        json={
            "article": {
                "title": "Tagged Article",
                "description": "Desc",
                "body": "Body",
                "tagList": ["redis", "celery"],
            }
        },
        headers=headers,
    )

    resp = await client.get("/api/tags")
    assert resp.status_code == 200
    assert resp.json()["tags"] == ["celery", "redis"]
