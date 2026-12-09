from httpx import AsyncClient
from pytest import MonkeyPatch

from app.core.config import get_settings
from tests.conftest import register_and_login


async def test_rate_limit_exceeded_returns_429(
    client: AsyncClient,
    monkeypatch: MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "RATE_LIMIT_PER_MINUTE", 3)

    for _ in range(3):
        ok_resp = await client.get("/api/tags")
        assert ok_resp.status_code == 200

    blocked = await client.get("/api/tags")
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


async def test_rate_limit_authenticated_user(
    client: AsyncClient,
    monkeypatch: MonkeyPatch,
) -> None:
    headers = await register_and_login(client, "ratelimituser", "rl@example.com")
    settings = get_settings()
    monkeypatch.setattr(settings, "RATE_LIMIT_PER_MINUTE", 2)

    for _ in range(2):
        ok_resp = await client.get("/api/user", headers=headers)
        assert ok_resp.status_code == 200

    blocked = await client.get("/api/user", headers=headers)
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
