from httpx import AsyncClient

from tests.conftest import register_and_login


async def test_article_crud_and_permissions(client: AsyncClient) -> None:
    alice_headers = await register_and_login(client, "alice", "alice@example.com")
    bob_headers = await register_and_login(client, "bob", "bob@example.com")

    create_resp = await client.post(
        "/api/articles",
        json={
            "article": {
                "title": "How to Build FastAPI Backends",
                "description": "A production guide",
                "body": "Use async SQLAlchemy and Redis.",
                "tagList": ["fastapi", "python"],
            }
        },
        headers=alice_headers,
    )
    assert create_resp.status_code == 201
    article = create_resp.json()["article"]
    slug = article["slug"]
    assert article["title"] == "How to Build FastAPI Backends"
    assert set(article["tagList"]) == {"fastapi", "python"}
    assert article["author"]["username"] == "alice"

    # Get single article
    get_resp = await client.get(f"/api/articles/{slug}")
    assert get_resp.status_code == 200
    assert get_resp.json()["article"]["slug"] == slug

    # Bob cannot update Alice's article
    forbidden_upd = await client.put(
        f"/api/articles/{slug}",
        json={"article": {"title": "Hijacked"}},
        headers=bob_headers,
    )
    assert forbidden_upd.status_code == 403

    # Alice can update her article (including title -> new slug and body)
    upd_resp = await client.put(
        f"/api/articles/{slug}",
        json={
            "article": {
                "title": "Updated FastAPI Title",
                "description": "Updated description",
                "body": "Updated body content",
            }
        },
        headers=alice_headers,
    )
    assert upd_resp.status_code == 200
    updated = upd_resp.json()["article"]
    assert updated["description"] == "Updated description"
    assert updated["body"] == "Updated body content"
    assert updated["slug"] != slug
    slug = updated["slug"]

    # Bob cannot delete Alice's article
    forbidden_del = await client.delete(f"/api/articles/{slug}", headers=bob_headers)
    assert forbidden_del.status_code == 403

    # Alice can delete her article
    del_resp = await client.delete(f"/api/articles/{slug}", headers=alice_headers)
    assert del_resp.status_code == 204

    get_deleted = await client.get(f"/api/articles/{slug}")
    assert get_deleted.status_code == 404


async def test_empty_feed_and_pagination(client: AsyncClient) -> None:
    alice_headers = await register_and_login(client, "alice", "alice@example.com")
    empty_feed = await client.get("/api/articles/feed", headers=alice_headers)
    assert empty_feed.status_code == 200
    assert empty_feed.json()["articlesCount"] == 0
    assert empty_feed.json()["articles"] == []

    for i in range(3):
        await client.post(
            "/api/articles",
            json={
                "article": {
                    "title": f"Paginated {i}",
                    "description": "Desc",
                    "body": "Body",
                }
            },
            headers=alice_headers,
        )

    page = await client.get("/api/articles?limit=2&offset=1")
    assert page.status_code == 200
    assert page.json()["articlesCount"] == 3
    assert len(page.json()["articles"]) == 2


async def test_favorites_filters_and_feed(client: AsyncClient) -> None:
    alice_headers = await register_and_login(client, "alice", "alice@example.com")
    bob_headers = await register_and_login(client, "bob", "bob@example.com")

    # Alice creates an article
    resp = await client.post(
        "/api/articles",
        json={
            "article": {
                "title": "Async Python",
                "description": "Asyncio deep dive",
                "body": "Content here",
                "tagList": ["asyncio"],
            }
        },
        headers=alice_headers,
    )
    slug = resp.json()["article"]["slug"]

    # Bob favorites it
    fav = await client.post(f"/api/articles/{slug}/favorite", headers=bob_headers)
    assert fav.status_code == 200
    assert fav.json()["article"]["favorited"] is True
    assert fav.json()["article"]["favoritesCount"] == 1

    # Filter by tag, author, favorited
    by_tag = await client.get("/api/articles?tag=asyncio")
    assert by_tag.status_code == 200
    assert by_tag.json()["articlesCount"] == 1

    by_author = await client.get("/api/articles?author=alice")
    assert by_author.json()["articlesCount"] == 1

    by_fav = await client.get("/api/articles?favorited=bob")
    assert by_fav.json()["articlesCount"] == 1

    # Bob follows Alice -> sees Alice's article in feed
    await client.post("/api/profiles/alice/follow", headers=bob_headers)
    feed = await client.get("/api/articles/feed", headers=bob_headers)
    assert feed.status_code == 200
    assert feed.json()["articlesCount"] == 1

    # Bob unfavorites
    unfav = await client.delete(f"/api/articles/{slug}/favorite", headers=bob_headers)
    assert unfav.status_code == 200
    assert unfav.json()["article"]["favorited"] is False
    assert unfav.json()["article"]["favoritesCount"] == 0
