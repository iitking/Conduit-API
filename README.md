<div align="center">

# Conduit API

**Production-ready REST API implementing the [RealWorld](https://github.com/gothinkster/realworld) specification with FastAPI, PostgreSQL, Redis, and Celery.**

[![CI](https://github.com/iitking/Conduit-API/actions/workflows/ci.yml/badge.svg)](https://github.com/iitking/Conduit-API/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## Overview

Conduit API is a Medium-style publishing backend built for high concurrency and clean separation of concerns. Beyond the core RealWorld spec (JWT auth, profiles, follow graph, articles, tags, favorites, comments, and personalized feeds), it includes:

- **Cache-Aside Reads:** Redis caching for `GET /api/articles` and `GET /api/tags` with automatic pattern invalidation on writes.
- **Sliding-Window Rate Limiting:** Per-user (authenticated) and per-IP (anonymous) request throttling backed by Redis sorted sets, returning `429 Too Many Requests` with `Retry-After`.
- **Async Background Jobs:** Celery workers offload side effects (new follower & comment notifications) so API latency stays predictable.
- **End-to-End Type Safety & Migrations:** Async SQLAlchemy 2.0, Pydantic v2, strict `mypy`, `ruff`, and versioned Alembic migrations.

---

## Architecture

```
                     ┌──────────────────┐
                     │    FastAPI API   │
  Client ──────────▶ │  (Async / Uvicorn│ ──────▶ PostgreSQL (Source of Truth)
                     │   + Rate Limit)  │ ──────▶ Redis (Cache + Sorted Sets)
                     └────────┬─────────┘
                              │ Enqueue Tasks
                              ▼
                     ┌──────────────────┐
                     │  Celery Worker   │ ──────▶ Async Notifications
                     └──────────────────┘
```

- **Read path:** Rate-limit check → Redis cache lookup → PostgreSQL fallback on miss → populate cache with TTL.
- **Write path:** JWT auth → Pydantic validation → PostgreSQL transaction → invalidate `articles:*` / `tags:*` keys → enqueue Celery task.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **API Framework** | FastAPI, Pydantic v2, Uvicorn |
| **Database & ORM** | PostgreSQL 16, SQLAlchemy 2.0 (`asyncpg`), Alembic |
| **Cache & Rate Limit** | Redis 7 (`redis.asyncio`) |
| **Task Queue** | Celery (Redis broker & result backend) |
| **Authentication** | JWT (`python-jose`), `bcrypt` password hashing |
| **Observability** | `structlog` structured logging, `/health` probe |
| **Testing & QA** | `pytest`, `pytest-asyncio`, `httpx`, `fakeredis`, `ruff`, `mypy` |
| **Infra & Load Test** | Docker, Docker Compose, GitHub Actions, Locust |

---

## Quick Start

### Run with Docker Compose (Recommended)

```bash
git clone https://github.com/iitking/Conduit-API.git
cd Conduit-API
cp .env.example .env
docker compose up --build
```

- **API Base URL:** `http://localhost:8000`
- **Swagger / OpenAPI Docs:** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health`

### Run Locally (Without Docker)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

---

## Configuration

Environment variables (see [`.env.example`](.env.example)):

| Variable | Description | Default / Example |
|---|---|---|
| `DATABASE_URL` | Async Postgres connection string | `postgresql+asyncpg://postgres:postgres@db:5432/conduit` |
| `REDIS_URL` | Redis connection string | `redis://redis:6379/0` |
| `SECRET_KEY` | JWT signing secret | `change-me-to-a-secure-random-string` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT expiration window (minutes) | `60` |
| `RATE_LIMIT_PER_MINUTE` | Max requests per minute per client | `100` |
| `CACHE_TTL_SECONDS` | Redis cache TTL in seconds | `60` |
| `ENVIRONMENT` | `development`, `production`, or `test` | `development` |
| `LOG_LEVEL` | Application log level | `INFO` |

---

## API Reference

Interactive documentation is served at `/docs` and `/redoc`.

| Domain | Method | Endpoint | Auth | Description |
|---|---|---|---|---|
| **Auth** | `POST` | `/api/users` | No | Register a new user |
| | `POST` | `/api/users/login` | No | Authenticate and receive JWT |
| | `GET` | `/api/user` | Yes | Get current user |
| | `PUT` | `/api/user` | Yes | Update current user |
| **Profiles** | `GET` | `/api/profiles/{username}` | Optional | Get public profile |
| | `POST` / `DELETE` | `/api/profiles/{username}/follow` | Yes | Follow / unfollow user |
| **Articles** | `GET` | `/api/articles` | Optional | List articles (`tag`, `author`, `favorited`, `limit`, `offset`) |
| | `GET` | `/api/articles/feed` | Yes | Feed from followed authors |
| | `POST` | `/api/articles` | Yes | Create article |
| | `GET` / `PUT` / `DELETE` | `/api/articles/{slug}` | Optional / Yes | Read, update, or delete article |
| | `POST` / `DELETE` | `/api/articles/{slug}/favorite` | Yes | Favorite / unfavorite article |
| **Comments** | `GET` / `POST` | `/api/articles/{slug}/comments` | Optional / Yes | List or add comments |
| | `DELETE` | `/api/articles/{slug}/comments/{id}` | Yes | Delete own comment |
| **Tags** | `GET` | `/api/tags` | No | List all tags |
| **Health** | `GET` | `/health` | No | Database & Redis readiness probe |

---

## Testing, Quality & Load Testing

The test suite runs against an in-memory async SQLite database (`aiosqlite`) and `fakeredis`, requiring zero external services locally:

```bash
# Run tests with coverage
pytest --cov=app --cov-report=term-missing

# Lint and static type check
ruff check app tests
mypy app
```

GitHub Actions CI (`.github/workflows/ci.yml`) runs `ruff`, `mypy`, `pytest` (enforcing `>=80%` coverage against live Postgres & Redis service containers), and builds the Docker image on every push and PR.

```bash
# Run Locust load tests against a running instance
locust -f locust/locustfile.py --host http://localhost:8000
```

---

## Project Structure

```text
.
├── app/
│   ├── api/routes/      # FastAPI route handlers (users, profiles, articles, comments, tags, health)
│   ├── cache/           # Async Redis cache helpers & pattern invalidation
│   ├── core/            # Config, JWT/bcrypt security, structlog setup, sliding-window rate limiter
│   ├── db/models/       # SQLAlchemy 2.0 ORM models & associations
│   ├── schemas/         # Pydantic v2 request/response contracts
│   ├── services/        # Business logic layer
│   └── tasks/           # Celery app & notification tasks
├── alembic/             # Database migrations
├── tests/               # Async pytest suite
├── locust/              # Load testing scenarios
├── .github/workflows/   # CI pipeline
├── Dockerfile
└── docker-compose.yml
```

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
