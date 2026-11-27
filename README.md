# TaskFlow API

![CI](https://github.com/VolodymyrQA/taskflow-api/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

A production-style REST API for managing projects and tasks. Built with **FastAPI**, **SQLAlchemy 2.0** and **PostgreSQL**, with JWT authentication, filtering, sorting, pagination, a full pytest suite, Docker and GitHub Actions CI.

## Features

- **JWT authentication.** Register and log in, with passwords hashed using bcrypt.
- **Per-user data isolation.** Users can only see and change their own projects and tasks. Requests for other users' resources return `404`, so they can't tell whether those resources exist.
- **Projects & tasks CRUD.** Partial updates via `PATCH`, and deleting a project also deletes its tasks.
- **Task querying.** Filter by status and priority, search title and description, sort by creation date, due date or priority, and paginate with `limit`/`offset`.
- **Project statistics.** Task counts by status, overdue tasks and completion rate.
- **Auto-generated docs.** Interactive Swagger UI at `/docs` and ReDoc at `/redoc`.
- **Tested.** Tests cover auth, access control, validation, filtering, sorting and pagination, running against an isolated in-memory database.
- **Containerized.** `docker compose up` starts the API with PostgreSQL.

## Tech stack

| Layer | Choice |
|---|---|
| Framework | FastAPI |
| ORM | SQLAlchemy 2.0 (typed `Mapped[]` models) |
| Validation | Pydantic v2 |
| Auth | OAuth2 password flow + JWT (PyJWT), bcrypt |
| Database | PostgreSQL (Docker) / SQLite (local dev & tests) |
| Testing | pytest, FastAPI TestClient, pytest-cov |
| Tooling | Ruff, Docker, GitHub Actions |

## Quick start

### Option 1: Docker (recommended)

```bash
docker compose up --build
```

Open http://localhost:8000/docs.

### Option 2: Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

### Run the tests

```bash
pytest --cov=app
```

## API overview

All endpoints except `/health`, `/auth/register` and `/auth/login` require an `Authorization: Bearer <token>` header.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/auth/register` | Create an account |
| `POST` | `/api/v1/auth/login` | Get an access token (form fields: `username` = email, `password`) |
| `GET` | `/api/v1/auth/me` | Current user |
| `POST` | `/api/v1/projects` | Create a project |
| `GET` | `/api/v1/projects` | List your projects |
| `GET` | `/api/v1/projects/{id}` | Get a project |
| `PATCH` | `/api/v1/projects/{id}` | Update a project |
| `DELETE` | `/api/v1/projects/{id}` | Delete a project and its tasks |
| `GET` | `/api/v1/projects/{id}/stats` | Task counts, overdue count, completion rate |
| `POST` | `/api/v1/projects/{id}/tasks` | Create a task |
| `GET` | `/api/v1/projects/{id}/tasks` | List tasks (filter, search, sort, paginate) |
| `GET` | `/api/v1/projects/{id}/tasks/{task_id}` | Get a task |
| `PATCH` | `/api/v1/projects/{id}/tasks/{task_id}` | Update a task |
| `DELETE` | `/api/v1/projects/{id}/tasks/{task_id}` | Delete a task |

**Task list query parameters:** `status` (`todo`, `in_progress`, `done`), `priority` (`low`, `medium`, `high`), `q` (text search), `sort` (`created_at`, `due_date`, `priority`; prefix with `-` for descending), `limit` (1–100, default 20), `offset`.

### Example

```bash
# Register and log in
curl -X POST localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","full_name":"Ada Lovelace","password":"supersecret1"}'

TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/login \
  -d "username=ada@example.com&password=supersecret1" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# Create a project and a task
curl -X POST localhost:8000/api/v1/projects -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"name":"Website relaunch"}'

curl -X POST localhost:8000/api/v1/projects/1/tasks -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Design landing page","priority":"high","due_date":"2026-12-15"}'

# High-priority tasks still to do, soonest due first
curl "localhost:8000/api/v1/projects/1/tasks?status=todo&priority=high&sort=due_date" \
  -H "Authorization: Bearer $TOKEN"
```

## Project structure

```
app/
├── main.py            # App setup, middleware, router registration
├── core/
│   ├── config.py      # Settings from environment variables
│   └── security.py    # Password hashing and JWT helpers
├── db.py              # Engine, session factory, declarative base
├── models.py          # SQLAlchemy models: User, Project, Task
├── schemas.py         # Pydantic request/response models
├── deps.py            # Auth and ownership dependencies
└── routers/
    ├── auth.py
    ├── projects.py
    └── tasks.py
tests/                 # pytest suite with an in-memory database per test
```

## Design decisions

- **Ownership checks live in a dependency** (`get_owned_project`). Every project and task route goes through it, so access control can't be forgotten on a new endpoint.
- **404 instead of 403** for other users' resources, so the API doesn't reveal which IDs exist.
- **Priority sorting uses a SQL `CASE` expression**, so `high > medium > low` is sorted correctly by the database rather than alphabetically.
- **Explicit nulls are rejected** on required fields in `PATCH` requests. Leaving out a field leaves it unchanged, while sending `null` for a required field returns a `422` error.
- **Tests use dependency overrides** with an in-memory SQLite database, so each test is isolated and the suite runs in seconds.

## Roadmap

- Alembic database migrations
- Refresh tokens
- Shared projects with member roles
- Rate limiting

## License

MIT
