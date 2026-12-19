# Fitness Assessment & Session Management Backend

Backend service for fitness assessment, session management, PDF reporting, and device telemetry built with **Django 5.1**, **Django REST Framework**, **PostgreSQL**, **Celery + Redis**, **ReportLab**, and **uv**, packaged with **Docker Compose** and **GitHub Actions CI**.

---

## Features

- **Authentication & Role-Based Access (`apps/users`)**:
  - JWT authentication (`djangorestframework-simplejwt`) with `ADMIN`, `TRAINER`, and `CLIENT` roles.
  - Trainer & Client profiles and recurring weekly Trainer Availability slots.
- **Client & Session Management (`apps/training_sessions`)**:
  - CRUD + Cancel endpoints (`/api/v1/sessions/` & `/api/v1/sessions/{id}/cancel/`).
  - Atomic booking (`transaction.atomic()` + `select_for_update()`), trainer availability validation, client overlap checks, and a PostgreSQL `ExclusionConstraint` (`btree_gist`) that prevents double bookings at the database level.
- **Fitness Assessments (`apps/assessments`)**:
  - Stores weight, height, auto-calculated BMI + BMI category, body fat %, muscle mass, resting heart rate, blood pressure, and VO2 max with database `CheckConstraint`s.
- **Async PDF Report Generation (`apps/reports`)**:
  - `POST /api/v1/reports/` queues a Celery task (`PENDING -> PROCESSING -> COMPLETED / FAILED`) using Redis and renders a downloadable PDF using ReportLab (`/api/v1/reports/{id}/download/`).
- **Device Telemetry Integration (`apps/devices`)**:
  - `POST /api/v1/telemetry/` ingests single or batch device readings (`device_id`, `session_id`, `intensity`, `duration_seconds`, `temperature_c`) and provides `/api/v1/telemetry/session-summary/{session_id}/`.
  - See [MQTT & Real-Time Extension](docs/mqtt_realtime_architecture.md).
- **API Documentation**:
  - Interactive Swagger UI at `/api/docs/`, ReDoc at `/api/redoc/`, and OpenAPI JSON/YAML schema at `/api/schema/`.

---

## Architecture & Technical Decisions

- **DRF ViewSets & Serializers**: Clean, uniform `ModelViewSet`/`GenericViewSet` endpoints with `DefaultRouter` and `ModelSerializer` validation (no HTML forms).
- **PostgreSQL-First Integrity**: Uses `ExclusionConstraint` + `btree_gist` alongside `select_for_update()` so overlapping trainer bookings are impossible even under concurrent requests.
- **Background Processing with `transaction.on_commit`**: Report tasks are dispatched to Celery only after the `PENDING` database row commits, avoiding worker race conditions.
- **Package Management with `uv`**: Fast, reproducible dependency locking via `pyproject.toml` and `uv.lock` locally and inside Docker.

See [ER Diagram & Database Schema](docs/er_diagram.md) and [Sample Assessment Report PDF](samples/sample_assessment_report.pdf).

---

## Quick Start (Docker Compose — Recommended)

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
   *(Update `SECRET_KEY` and `POSTGRES_PASSWORD` in `.env` before running.)*

2. Start PostgreSQL, Redis, Django API, and Celery Worker:
   ```bash
   docker compose up --build -d
   ```
   *(If ports `8000`, `5432`, or `6379` are already used on your host, set `WEB_HOST_PORT=8001`, `POSTGRES_HOST_PORT=5433`, and `REDIS_HOST_PORT=6380` in `.env`.)*

3. Verify the service is healthy:
   - Health check: `http://localhost:8000/health/`
   - Swagger UI: `http://localhost:8000/api/docs/`
   - ReDoc: `http://localhost:8000/api/redoc/`

4. (Optional) Load sample demo data (accounts, trainer availability, sessions, assessment, and device telemetry):
   ```bash
   docker compose exec web python manage.py seed_demo
   ```
   Demo credentials created by `seed_demo` (password for all: `DemoPass123!`):
   - `admin_demo` (`ADMIN`)
   - `trainer_demo` (`TRAINER`, Mon–Fri `09:00–17:00` UTC availability)
   - `client_demo` (`CLIENT`)

5. (Optional) Create an admin superuser manually:
   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

---

## Local Development with `uv`

1. Install dependencies:
   ```bash
   uv sync
   ```
2. Ensure PostgreSQL and Redis are running (or start just `db` and `redis` with `docker compose up -d db redis`) and set `POSTGRES_HOST=localhost` in `.env`.
3. Run migrations, optionally seed demo data, and start the API + Celery worker:
   ```bash
   uv run python manage.py migrate
   uv run python manage.py seed_demo
   uv run python manage.py runserver
   # In a separate terminal:
   uv run celery -A config worker --loglevel=info
   ```

---

## Running Automated Tests & Linting

```bash
# Lint with Ruff
uv run ruff check .

# Django system & migration checks
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run

# Run pytest suite (requires PostgreSQL for ExclusionConstraint)
uv run pytest -v
```

---

## Key API Endpoints

| Resource | Endpoints |
| :--- | :--- |
| Auth | `POST /api/v1/auth/register/`, `POST /api/v1/auth/token/`, `POST /api/v1/auth/token/refresh/`, `GET /api/v1/auth/me/` |
| Trainers & Availability | `GET/PATCH /api/v1/trainers/`, `GET/POST/PATCH/DELETE /api/v1/availability/` |
| Clients | `GET/PATCH /api/v1/clients/` |
| Sessions | `GET/POST /api/v1/sessions/`, `GET/PATCH/DELETE /api/v1/sessions/{id}/`, `POST /api/v1/sessions/{id}/cancel/` |
| Assessments | `GET/POST/PATCH/DELETE /api/v1/assessments/` |
| Reports | `POST/GET /api/v1/reports/`, `GET /api/v1/reports/{id}/`, `GET /api/v1/reports/{id}/download/` |
| Telemetry | `POST/GET /api/v1/telemetry/`, `GET /api/v1/telemetry/session-summary/{session_id}/` |
| Docs & Health | `GET /api/docs/`, `GET /api/redoc/`, `GET /api/schema/`, `GET /health/` |
