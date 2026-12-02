# ServiceHub Backend

Docs: [https://servicehub-be-6bjr.onrender.com/docs](https://servicehub-be-6bjr.onrender.com/docs)

Async REST API for **ServiceHub** — a service marketplace and booking platform built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.x (`asyncpg`)**, and **Alembic**.

---

## Tech Stack

- **Runtime:** Python 3.15 (`.venv/bin/python`)
- **Web Framework:** FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`
- **Database & ORM:** PostgreSQL with async SQLAlchemy 2.x (`asyncpg` driver)
- **Migrations:** Alembic (`migrations/`)

---

## Project Structure

```text
backend/
├── .env.example              # Environment variable template
├── alembic.ini               # Alembic configuration (script_location = migrations)
├── AGENTS.md                 # Architecture & coding conventions
├── app/
│   ├── main.py               # FastAPI app, CORS, exception handlers, /api/v1 router
│   ├── core/
│   │   ├── config.py         # Pydantic Settings loading .env
│   │   ├── database.py       # Async engine, SessionLocal, Base, get_db()
│   │   ├── dependencies.py   # Auth & RBAC dependencies (get_current_user, require_roles)
│   │   ├── exceptions.py     # Domain exceptions & global JSON error handlers
│   │   └── security.py       # Argon2 hashing & JWT encode/decode helpers
│   ├── models/
│   │   ├── enums.py          # UserRole, BookingStatus
│   │   ├── user.py           # User -> users table
│   │   ├── service.py        # Service -> services table
│   │   └── booking.py        # Booking -> bookings table
│   ├── schemas/
│   │   ├── auth.py           # Auth request/response schemas
│   │   ├── service.py        # Service create/update/filter/pagination schemas
│   │   └── booking.py        # Booking create/status/filter/pagination schemas
│   ├── services/
│   │   ├── auth.py           # Registration, login, JWT creation
│   │   ├── service_service.py# Service CRUD, filtering, sorting, pagination
│   │   └── booking_service.py# Booking creation, history, cancellation, status workflow
│   └── routers/
│       ├── auth.py           # /api/v1/auth endpoints
│       ├── services.py       # /api/v1/services endpoints
│       ├── bookings.py       # /api/v1/bookings endpoints
│       └── admin_bookings.py # /api/v1/admin/bookings endpoints
├── migrations/
│   ├── env.py                # Async Alembic runner
│   └── versions/             # Database migration scripts
└── scripts/
    ├── seed_admin.py         # Seed initial ADMIN user
    └── seed_services.py      # Ensure admin exists and seed 100 services
```

---

## Prerequisites

- **Python 3.15** with the project virtual environment at `.venv/`
- **PostgreSQL** running locally (or accessible via `database_url`)

---

## Environment Setup

1. Create `.env` from the example template:

   ```bash
   cp .env.example .env
   ```

2. Update `.env` with your local database credentials and a strong `SECRET_KEY` (minimum 32 characters). You can generate one with:

   ```bash
   .venv/bin/python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

### Environment Variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `app_name` | Yes | — | Application title (e.g. `Service_Hub`) |
| `database_url` | Yes | — | PostgreSQL connection URL (`postgresql://` is automatically normalized to `postgresql+asyncpg://`) |
| `frontend_url` | Yes | — | Allowed frontend origin added to CORS (e.g. `http://localhost:3000`) |
| `SECRET_KEY` | Yes | — | JWT signing secret (at least 32 characters) |
| `ALGORITHM` | No | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` | Access token and cookie lifetime in minutes (`> 0`) |
| `COOKIE_NAME` | No | `access_token` | Name of the `HttpOnly` auth cookie |
| `COOKIE_SECURE` | No | `true` | Set `false` for local HTTP development, `true` in production HTTPS |
| `COOKIE_SAMESITE` | No | `lax` | Cookie `SameSite` policy (`lax`, `strict`, or `none`) |
| `COOKIE_DOMAIN` | No | `None` | Optional cookie domain (blank values are treated as `None`) |

---

## Database Migrations

Ensure your target PostgreSQL database exists (e.g. `servicehub`), then apply all migrations:

```bash
alembic upgrade head
```

When modifying SQLAlchemy models in `app/models/`:

1. Ensure the model is imported in `migrations/env.py`.
2. Generate a new migration:

   ```bash
   .venv/bin/alembic revision --autogenerate -m "describe_change"
   ```

3. Inspect the generated file in `migrations/versions/` and apply it:

   ```bash
   .venv/bin/alembic upgrade head
   ```

---

## Seeding Data

### Seed Admin User

Creates the initial admin account (`admin@admin.com` / `admin123`, role `ADMIN`) if it does not already exist:

```bash
python scripts/seed_admin.py
```

### Seed 100 Services

Ensures the admin user exists first and idempotently seeds 100 distinct services across 10 categories (`Cleaning`, `Plumbing`, `Electrical`, `HVAC`, `Appliance Repair`, `Handyman & Carpentry`, `Painting & Flooring`, `Lawn & Garden`, `Pest Control`, `IT & Smart Home`) using `created_by=<admin.id>`:

```bash
python scripts/seed_services.py
```

---

## Running the Server

Start the development server from `backend/`:

```bash
uvicorn app.main:app --reload
```

Or using FastAPI CLI:

```bash
fastapi dev app/main.py
```

Once running:

- **API Base URL:** `http://localhost:8000/api/v1`
- **Health Check:** `http://localhost:8000/api/v1/health`
- **Swagger UI:** `http://localhost:8000/docs`

---

## Running with Docker

Build the backend image from `backend/`:

```bash
docker build -t servicehub-backend .
```

Run the container while passing your `.env` file (which provides `database_url`, `SECRET_KEY`, and app settings):

```bash
docker run --name servicehub-backend --env-file .env -p 8000:8000 servicehub-backend
```

> **Note:** If your PostgreSQL database is running on the host machine, use `host.docker.internal` instead of `localhost` in `database_url` (or pass `-e database_url=postgresql+asyncpg://postgres:postgres@host.docker.internal:5432/servicehub`).

On startup, `scripts/docker-entrypoint.sh` automatically runs:

1. `alembic upgrade head` (controlled by `RUN_MIGRATIONS=true`)
2. `python scripts/seed_admin.py` and `python scripts/seed_services.py` (controlled by `RUN_SEED=true`)
3. `uvicorn app.main:app --host 0.0.0.0 --port 8000`

You can also run the seed scripts manually inside a running container:

```bash
docker exec servicehub-backend python scripts/seed_admin.py
docker exec servicehub-backend python scripts/seed_services.py
```

---

## API Endpoints (`/api/v1`)

Authentication uses an `HttpOnly` JWT cookie (`access_token` by default) issued on login.

### System

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/` | Public | Root greeting |
| `GET` | `/api/v1/health` | Public | Health check (`{"status": "ok"}`) |

### Auth (`/api/v1/auth`)

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Public | Register a new `CUSTOMER` account |
| `POST` | `/api/v1/auth/login` | Public | Verify credentials and set `HttpOnly` JWT cookie |
| `POST` | `/api/v1/auth/signout` | Public | Clear authentication cookie |
| `GET` | `/api/v1/auth/me` | Authenticated | Get current user profile |
| `GET` | `/api/v1/auth/admin-check` | `ADMIN` | Verify admin role access |

### Services (`/api/v1/services`)

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/services` | `CUSTOMER`, `ADMIN` | List services with search, category, price range, availability, active filter (admin), sorting, and pagination |
| `GET` | `/api/v1/services/{service_id}` | `CUSTOMER`, `ADMIN` | Retrieve a single service (inactive services hidden from customers) |
| `POST` | `/api/v1/services` | `ADMIN` | Create a new service |
| `PATCH` | `/api/v1/services/{service_id}` | `ADMIN` | Partially update a service |
| `PATCH` | `/api/v1/services/{service_id}/toggle-active` | `ADMIN` | Toggle `is_active` flag |
| `DELETE` | `/api/v1/services/{service_id}` | `ADMIN` | Permanently delete a service (blocked if referenced by bookings) |

### Customer Bookings (`/api/v1/bookings`)

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/v1/bookings` | Authenticated | Create a booking for an active, available service (`scheduled_at` must be timezone-aware and in the future) |
| `GET` | `/api/v1/bookings` | Authenticated | List current user's bookings with status, date range, service filter, sorting, and pagination |
| `GET` | `/api/v1/bookings/{booking_id}` | `CUSTOMER` (owner), `ADMIN` | Retrieve a single booking |
| `PATCH` | `/api/v1/bookings/{booking_id}/cancel` | Authenticated (owner) | Cancel a `PENDING` or `CONFIRMED` booking |

### Admin Bookings (`/api/v1/admin/bookings`)

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/admin/bookings` | `ADMIN` | List all customer bookings with filtering, sorting, and pagination |
| `PATCH` | `/api/v1/admin/bookings/{booking_id}/status` | `ADMIN` | Transition booking status using the workflow state machine |

---

## Booking Status State Machine

Allowed status transitions enforced by `app/services/booking_service.py`:

- `PENDING` → `CONFIRMED`, `CANCELLED`
- `CONFIRMED` → `IN_PROGRESS`, `CANCELLED`
- `IN_PROGRESS` → `COMPLETED`
- `COMPLETED` → *(terminal)*
- `CANCELLED` → *(terminal)*

---

## Error Responses

All errors are serialized consistently via `app/core/exceptions.py`:

```json
{
  "detail": "Human-readable error message or validation error list",
  "error_code": "machine_readable_error_code"
}
```
