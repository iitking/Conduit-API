from httpx import AsyncClient


async def test_register_and_login(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/users",
        json={
            "user": {
                "username": "alice",
                "email": "alice@example.com",
                "password": "password123",
            }
        },
    )
    assert reg.status_code == 201
    user = reg.json()["user"]
    assert user["username"] == "alice"
    assert user["email"] == "alice@example.com"
    assert user["token"]

    login = await client.post(
        "/api/users/login",
        json={"user": {"email": "alice@example.com", "password": "password123"}},
    )
    assert login.status_code == 200
    assert login.json()["user"]["username"] == "alice"
    assert login.json()["user"]["token"]


async def test_register_duplicate_fails(client: AsyncClient) -> None:
    payload = {
        "user": {
            "username": "alice",
            "email": "alice@example.com",
            "password": "password123",
        }
    }
    assert (await client.post("/api/users", json=payload)).status_code == 201
    dup = await client.post("/api/users", json=payload)
    assert dup.status_code == 422

    dup_username = await client.post(
        "/api/users",
        json={
            "user": {
                "username": "alice",
                "email": "alice2@example.com",
                "password": "password123",
            }
        },
    )
    assert dup_username.status_code == 422


async def test_login_invalid_password(client: AsyncClient) -> None:
    await client.post(
        "/api/users",
        json={
            "user": {
                "username": "bob",
                "email": "bob@example.com",
                "password": "password123",
            }
        },
    )
    resp = await client.post(
        "/api/users/login",
        json={"user": {"email": "bob@example.com", "password": "wrong"}},
    )
    assert resp.status_code == 401


async def test_current_user_and_update(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/users",
        json={
            "user": {
                "username": "carol",
                "email": "carol@example.com",
                "password": "password123",
            }
        },
    )
    token = reg.json()["user"]["token"]
    headers = {"Authorization": f"Token {token}"}

    me = await client.get("/api/user", headers=headers)
    assert me.status_code == 200
    assert me.json()["user"]["username"] == "carol"

    upd = await client.put(
        "/api/user",
        json={
            "user": {
                "email": "carol_new@example.com",
                "username": "carol_new",
                "password": "newpassword123",
                "bio": "Backend engineer",
                "image": "https://example.com/pic.png",
            }
        },
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["user"]["email"] == "carol_new@example.com"
    assert upd.json()["user"]["username"] == "carol_new"
    assert upd.json()["user"]["bio"] == "Backend engineer"
    assert upd.json()["user"]["image"] == "https://example.com/pic.png"

    # Login with updated credentials and test Bearer scheme
    relogin = await client.post(
        "/api/users/login",
        json={"user": {"email": "carol_new@example.com", "password": "newpassword123"}},
    )
    assert relogin.status_code == 200
    new_token = relogin.json()["user"]["token"]
    bearer_me = await client.get("/api/user", headers={"Authorization": f"Bearer {new_token}"})
    assert bearer_me.status_code == 200
    assert bearer_me.json()["user"]["username"] == "carol_new"


async def test_update_user_conflict(client: AsyncClient) -> None:
    await client.post(
        "/api/users",
        json={"user": {"username": "dave", "email": "dave@example.com", "password": "password123"}},
    )
    eve = await client.post(
        "/api/users",
        json={"user": {"username": "eve", "email": "eve@example.com", "password": "password123"}},
    )
    eve_headers = {"Authorization": f"Token {eve.json()['user']['token']}"}

    dup_email = await client.put(
        "/api/user",
        json={"user": {"email": "dave@example.com"}},
        headers=eve_headers,
    )
    assert dup_email.status_code == 422

    dup_username = await client.put(
        "/api/user",
        json={"user": {"username": "dave"}},
        headers=eve_headers,
    )
    assert dup_username.status_code == 422


async def test_current_user_unauthenticated(client: AsyncClient) -> None:
    resp = await client.get("/api/user")
    assert resp.status_code == 401

    bad_token = await client.get("/api/user", headers={"Authorization": "Token invalid.jwt.here"})
    assert bad_token.status_code == 401

    bad_scheme = await client.get("/api/user", headers={"Authorization": "Basic abc"})
    assert bad_scheme.status_code == 401
