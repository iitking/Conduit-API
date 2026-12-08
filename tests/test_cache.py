from httpx import AsyncClient
from redis.asyncio import Redis

from tests.conftest import register_and_login


async def test_articles_and_tags_caching_and_invalidation(
    client: AsyncClient,
    fake_redis: Redis,
) -> None:
    headers = await register_and_login(client, "alice", "alice@example.com")

    # Initial read populates cache
    first = await client.get("/api/articles")
    assert first.status_code == 200
    assert first.json()["articlesCount"] == 0
    assert await fake_redis.get("articles:list:anon:None:None:None:20:0") is not None

    tags_first = await client.get("/api/tags")
    assert tags_first.status_code == 200
    assert await fake_redis.get("tags:all") is not None

    # Creating an article invalidates both caches
    await client.post(
        "/api/articles",
        json={
            "article": {
                "title": "Cached Article",
                "description": "Desc",
                "body": "Body",
                "tagList": ["cache"],
            }
        },
        headers=headers,
    )

    assert await fake_redis.get("articles:list:anon:None:None:None:20:0") is None
    assert await fake_redis.get("tags:all") is None

    second = await client.get("/api/articles")
    assert second.status_code == 200
    assert second.json()["articlesCount"] == 1
