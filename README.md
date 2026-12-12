# Conduit API

Backend implementation of the [RealWorld](https://github.com/gothinkster/realworld) API spec built with FastAPI, async SQLAlchemy, PostgreSQL, Redis, and Celery.

## Stack

- **API:** FastAPI, Pydantic v2
- **Database:** PostgreSQL, SQLAlchemy 2.0 (async), Alembic
- **Cache & Rate Limiting:** Redis
- **Background Worker:** Celery (Redis broker)
- **Auth:** JWT (`python-jose`), `bcrypt`
- **Testing & Tooling:** `pytest`, `httpx`, `ruff`, `mypy`, Locust, Docker Compose

## Quick Start

### Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

- API: `http://localhost:8000`
- OpenAPI docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### Local Development

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

## Configuration

See [`.env.example`](.env.example) for all environment variables:

| Variable | Description |
|---|---|
| `DATABASE_URL` | Async Postgres connection string (`postgresql+asyncpg://...`) |
| `REDIS_URL` | Redis connection string |
| `SECRET_KEY` | JWT signing key |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL in minutes |
| `RATE_LIMIT_PER_MINUTE` | Sliding-window request limit per minute |
| `CACHE_TTL_SECONDS` | Default TTL for cached read responses |
| `ENVIRONMENT` | `development`, `production`, or `test` |
| `LOG_LEVEL` | Logging level (`INFO`, `DEBUG`, etc.) |

## Endpoints

All RealWorld endpoints are mounted under `/api`:

- **Users & Auth:** `POST /api/users`, `POST /api/users/login`, `GET /api/user`, `PUT /api/user`
- **Profiles:** `GET /api/profiles/{username}`, `POST/DELETE /api/profiles/{username}/follow`
- **Articles:** `GET /api/articles`, `GET /api/articles/feed`, `POST /api/articles`, `GET/PUT/DELETE /api/articles/{slug}`, `POST/DELETE /api/articles/{slug}/favorite`
- **Comments:** `GET/POST /api/articles/{slug}/comments`, `DELETE /api/articles/{slug}/comments/{id}`
- **Tags & Health:** `GET /api/tags`, `GET /health`

## Notes on Implementation

- **Caching:** `GET /api/articles` and `GET /api/tags` cache serialized responses in Redis and invalidate `articles:*` / `tags:*` keys on article writes.
- **Rate Limiting:** Redis sorted-set sliding window (`ZREMRANGEBYSCORE` / `ZCARD` / `ZADD`), keyed by authenticated user ID or client IP, returning `429` with `Retry-After`.
- **Async Workers:** Follow and comment notifications are enqueued to Celery so write endpoints stay fast.

## Tests & Checks

Tests use an in-memory SQLite database (`aiosqlite`) and `fakeredis` so they run without external services:

```bash
pytest --cov=app --cov-report=term-missing
ruff check app tests
mypy app
```

## Load Testing

```bash
locust -f locust/locustfile.py --host http://localhost:8000
```

## License

MIT

---

## 👨‍💻 Author

<div align="center">
  <a href="https://github.com/iitking">
    <img src="https://github.com/iitking.png" width="115" height="115" alt="Nivesh Kumar Meena" style="border-radius: 50%;">
  </a>
  <h3><strong>Nivesh Kumar Meena</strong></h3>
  <p><strong>AI Systems Architect · MLOps Engineer</strong> | B.Tech Electrical Engineering, <strong>IIT Roorkee</strong></p>
  <p><em>Specializing in production-grade Agentic AI architectures, GraphRAG reasoning engines, and resilient RAGOps pipelines.</em></p>

  <p>
    <a href="https://www.linkedin.com/in/nivesh-kumar-meena-a31465221/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn"></a>
    <a href="https://github.com/iitking"><img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"></a>
    <a href="mailto:niveshkr149@gmail.com"><img src="https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white" alt="Email"></a>
  </p>
</div>

---

<div align="center">
  <sub>Released under the MIT License · © 2026 Nivesh Kumar Meena</sub>
</div>
