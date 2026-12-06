from httpx import AsyncClient

from tests.conftest import register_and_login


async def test_get_profile_and_follow_unfollow(client: AsyncClient) -> None:
    alice_headers = await register_and_login(client, "alice", "alice@example.com")
    await register_and_login(client, "bob", "bob@example.com")

    anon_profile = await client.get("/api/profiles/bob")
    assert anon_profile.status_code == 200
    assert anon_profile.json()["profile"]["username"] == "bob"
    assert anon_profile.json()["profile"]["following"] is False

    follow = await client.post("/api/profiles/bob/follow", headers=alice_headers)
    assert follow.status_code == 200
    assert follow.json()["profile"]["following"] is True

    # Authenticated GET profile reflects following=True
    auth_profile = await client.get("/api/profiles/bob", headers=alice_headers)
    assert auth_profile.status_code == 200
    assert auth_profile.json()["profile"]["following"] is True

    unfollow = await client.delete("/api/profiles/bob/follow", headers=alice_headers)
    assert unfollow.status_code == 200
    assert unfollow.json()["profile"]["following"] is False


async def test_follow_self_rejected(client: AsyncClient) -> None:
    alice_headers = await register_and_login(client, "alice", "alice@example.com")
    resp = await client.post("/api/profiles/alice/follow", headers=alice_headers)
    assert resp.status_code == 400


async def test_profile_not_found(client: AsyncClient) -> None:
    resp = await client.get("/api/profiles/nonexistent")
    assert resp.status_code == 404
