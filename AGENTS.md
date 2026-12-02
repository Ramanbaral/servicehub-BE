# AGENTS.md — ServiceHub Backend

Instructions for AI coding agents working in `/Users/ramanbaral/projects/fullstack-dev-assignment/backend`.

## Tech Stack & Environment

- **Language / Runtime:** Python 3.15 (`.venv/bin/python`)
- **Framework:** FastAPI (`app/main.py`), Pydantic v2 & `pydantic-settings`
- **Database / ORM:** PostgreSQL via async SQLAlchemy 2.x (`asyncpg` driver)
- **Migrations:** Alembic (`alembic.ini`, `migrations/`)
- **API Prefix:** `/api/v1`

Always use the project virtual environment:

- Run dev server: `.venv/bin/uvicorn app.main:app --reload` (or `.venv/bin/fastapi dev app/main.py`)
- Verify app imports: `.venv/bin/python -c "import app.main"`
- Create migration: `.venv/bin/alembic revision --autogenerate -m "describe_change"`
- Apply migrations: `.venv/bin/alembic upgrade head`

Note: No `pyproject.toml`, `requirements.txt`, `tests/` directory, or `pytest`/`ruff` installation currently exists in this repo. Do not assume test runners or linters are installed without checking `.venv/bin/`.

---

## Project Folder Structure

Strictly place every new file in its designated layer. Do not mix layers or place feature code directly in `app/main.py`.

```text
backend/
├── .env                  # Local secrets & env vars (gitignored; never commit)
├── alembic.ini           # Alembic config (script_location = migrations)
├── app/
│   ├── main.py           # FastAPI app, CORS, logging, /api/v1 router mounting
│   ├── core/             # App-wide config, DB engine/session, auth/security, dependencies
│   │   ├── config.py     # Settings(BaseSettings) loading .env
│   │   └── database.py   # Async engine, SessionLocal, Base, get_db()
│   ├── models/           # SQLAlchemy ORM models & DB enums only
│   │   ├── enums.py      # UserRole, BookingStatus
│   │   ├── user.py       # User -> users table
│   │   ├── service.py    # Service -> services table
│   │   └── booking.py    # Booking -> bookings table
│   ├── schemas/          # Pydantic v2 request/response schemas only
│   ├── services/         # Business logic & async DB query orchestration only
│   └── routers/          # FastAPI APIRouter endpoint definitions only
└── migrations/
    ├── env.py            # Async Alembic runner (imports all ORM models)
    └── versions/         # Revision scripts
```

If adding tests later, create a top-level `tests/` directory mirroring `app/` (e.g., `tests/routers/`, `tests/services/`).

---

## Layer Boundaries & Placement Rules

When implementing a feature (e.g., auth, users, services, bookings), split code cleanly across layers:

### 1. `app/core/` — Configuration, Database & Cross-Cutting Infrastructure
- **Settings (`app/core/config.py`):** Add all new environment variables to `Settings(BaseSettings)` (currently `app_name`, `database_url`, `frontend_url`). Never read `os.environ` or `.env` ad hoc in routers/services. Keep `ensure_asyncpg_driver` so `postgresql://` normalizes to `postgresql+asyncpg://`.
- **Database (`app/core/database.py`):** Reuse `Base`, `SessionLocal`, and `get_db()` (`AsyncSession`). Do not create separate engines or session makers.
- **New cross-cutting modules:** Place JWT/password hashing helpers in `app/core/security.py`, shared FastAPI dependencies (e.g., `get_current_user`, role guards) in `app/core/dependencies.py`, and custom app exceptions in `app/core/exceptions.py`.

### 2. `app/models/` — SQLAlchemy ORM Models & Enums
- Put **only** SQLAlchemy table definitions (`Base` subclasses) in `app/models/<domain>.py` and shared `str, enum.Enum` classes in `app/models/enums.py`.
- **Never** import FastAPI, `APIRouter`, or Pydantic schemas into `app/models/`.
- Follow existing model conventions:
  - Inherit from `Base` (`created_at` and `updated_at` timezone-aware columns are inherited automatically).
  - Use `from __future__ import annotations` and `TYPE_CHECKING` blocks for relationship type imports.
  - Use SQLAlchemy 2.0 `Mapped[...]` and `mapped_column(...)`.
  - Use `uuid.UUID` (`Uuid(as_uuid=True)`, `primary_key=True`, `default=uuid.uuid4`) for primary and foreign keys.
  - Use explicit `CheckConstraint`s, `ForeignKey(..., ondelete=...)`, named PostgreSQL native enums (`Enum(..., name="...", native_enum=True)` with `server_default`), and `ix_<table>_<purpose>` index names (as in `app/models/booking.py`).
- **Mandatory Alembic registration:** Whenever you add a new model file in `app/models/`, import the model class in `migrations/env.py` alongside `User`, `Service`, and `Booking` so `alembic revision --autogenerate` detects it.

### 3. `app/schemas/` — Pydantic v2 Contracts
- Place all request bodies, query param models, and response DTOs in `app/schemas/<domain>.py` (e.g., `auth.py`, `user.py`, `service.py`, `booking.py`).
- Keep API schemas strictly separate from `app/models/`. Never expose raw ORM models (especially `User.password`) directly from endpoints.
- Use Pydantic v2 APIs (`ConfigDict(from_attributes=True)`, `Field`, `@field_validator`, `@model_validator`), not deprecated v1 `class Config` or `@validator`.

### 4. `app/services/` — Business Logic & Data Access
- Place all business rules, validation beyond schema syntax, authorization checks, state transitions (e.g., `BookingStatus` lifecycle), and SQLAlchemy `select`/`insert`/`update` queries in `app/services/<domain>.py` (or `<domain>_service.py`, consistently across the folder).
- Use async SQLAlchemy 2.0 style (`await db.execute(select(...))`, `await db.commit()`, `await db.refresh(...)`) with `AsyncSession`.
- Keep `app/services/` decoupled from FastAPI HTTP transport details where practical (avoid passing `Request`/`Response` objects into services).

### 5. `app/routers/` — HTTP Endpoints
- Create one router module per domain in `app/routers/<domain>.py` (e.g., `auth.py`, `users.py`, `services.py`, `bookings.py`) defining an `APIRouter`.
- Keep route handlers thin:
  1. Accept validated inputs from `app/schemas/`.
  2. Inject `db: AsyncSession = Depends(get_db)` and auth dependencies from `app/core/`.
  3. Call functions/methods in `app/services/`.
  4. Return response schemas with explicit `response_model=...` and `status_code=...`.
- **Never** write raw SQLAlchemy queries or complex business logic inside `app/routers/`.
- Register every router in `app/main.py` under `/api/v1` (either on `api_router` or via `app.include_router(..., prefix="/api/v1")`).

### 6. `app/main.py` — Application Entrypoint
- Keep `app/main.py` limited to app initialization, logging, middleware (CORS), global exception handlers, health/root endpoints, and mounting routers from `app/routers/`.

---

## Coding & Migration Rules

- **Imports:** Run commands from `backend/` and prefer absolute `app.*` imports (e.g., `from app.core.database import Base, get_db`, `from app.models.user import User`) for consistency across `app/` and `migrations/env.py`.
- **Async consistency:** Never introduce blocking/sync database drivers or `Session` calls into FastAPI request paths; use `AsyncSession` and `await` throughout.
- **Database schema changes:** Never edit already-applied files in `migrations/versions/`. After changing `app/models/`, always generate a new Alembic revision and inspect the generated `upgrade()`/`downgrade()` (especially PostgreSQL `ENUM` creation/dropping and indexes) before running `alembic upgrade head`.
- **Secrets & config:** Never commit `.env` or hardcode database URLs, JWT secrets, or credentials in source files. If adding new required env vars to `Settings`, document them (or provide a `.env.example` without real secrets).
