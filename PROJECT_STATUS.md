# Observa project status

This document describes the implementation currently present in the
repository. It is the place to check what has been built and what remains in
progress; it should be updated as implementation changes.

## Overview

Observa is an open-source observability platform with a React web console and a
FastAPI service. The UI supports deterministic sample data by default, so most
screens can be explored without starting the API. The project is in active
development and is not yet a complete production-ready observability service.

## What is built

### Web console

The `web/` application is a React 18, TypeScript, and Vite single-page app. Its
routes cover:

| Area | Screens |
| --- | --- |
| Public and account | Landing page, sign-in, sign-up |
| Observability | System overview, log explorer, trace list and detail, metrics explorer, alerts |
| Projects | Project list, create-project wizard, project detail and settings |
| Teams | Team list and team detail |
| Settings | Workspace, credentials, profile, security, preferences, organizations |

Shared UI includes the app shell and navigation, command palette, tables,
drawers, modals, toasts, time-series charts, and seeded mock data. See
[`web/docs/features.md`](web/docs/features.md) for the route and interaction
inventory and [`web/docs/architecture.md`](web/docs/architecture.md) for the
frontend structure and data flow.

### Backend

The `src/observa/` service is a FastAPI application. Implemented areas include:

- Account registration, login, logout, and cookie-backed sessions.
- Project, team, and project-ingestion-credential endpoints.
- Log, metric, and trace query endpoints.
- Telemetry ingestion routes, including OTLP-oriented ingestion.
- Liveness, readiness, and component health endpoints.
- SQLAlchemy models and Alembic migrations for relational data.
- DuckDB storage/query utilities and worker entry points for logs, metrics,
  and traces.

The current automated backend tests cover health, teams, and project
credentials. See `tests/` for the test files.

## Technology and infrastructure

| Part | Tools |
| --- | --- |
| Web | React 18, TypeScript, Vite, Tailwind CSS, React Router |
| API | Python 3.13+, FastAPI, Uvicorn/Gunicorn, Pydantic |
| Relational data | SQLAlchemy, Alembic, PostgreSQL (`asyncpg`) |
| Telemetry storage | DuckDB utilities and local storage |
| Other infrastructure | Redis client and configuration; readiness includes a Redis probe when a Redis URL is attached to app state |

There is no checked-in Docker Compose configuration. Required infrastructure
services must be run separately.

## API and health endpoints

Most application routes are grouped under `/v1`. Implemented groups include
authentication (`/v1/auth`), projects (`/v1/project`), logs (`/v1/logs`),
metrics (`/v1/metrics/query`), traces (`/v1/traces`), ingestion, teams, and
project credentials. Request and response schemas are defined alongside the
routes in `src/observa/server/`.

Health routes include:

- `GET /health` — process liveness.
- `GET /ready` — readiness and configured dependency checks.
- `GET /api/health` — application status and version.
- `GET /api/health/database` — database connectivity.
- `GET /api/health/storage` — DuckDB storage availability.

## In progress and known gaps

- **Mock-first UI:** the frontend defaults to seeded data. Live API mode exists,
  but not every screen/resource is wired to a matching backend route.
- **Auth integration:** backend account/session routes exist, while the
  frontend sign-in and registration screens currently follow mock flows. SSO,
  password recovery, email verification, and MFA are not complete end-to-end.
- **Alerts and settings:** alert rules/incidents, credential listing, event
  feeds, several workspace settings, and many create/update/delete actions are
  represented in the UI but do not have complete backend implementations.
- **Telemetry pipeline:** ingestion endpoints, storage modules, and workers
  exist, but a production-grade end-to-end ingest, processing, retention, and
  query pipeline still needs integration and operational validation.
- **Infrastructure and operations:** deployment setup is not checked in.
  Migrations, backups, retention behavior, scaling, and production monitoring
  need fuller runbooks and validation.
- **Backend coverage:** auth, ingestion, logs, metrics, traces, and frontend
  behavior need broader automated coverage.
- **SQLite development setup:** development settings select SQLite by default,
  but `aiosqlite` is missing from declared project dependencies. Use PostgreSQL
  for a backend run unless `aiosqlite` is installed separately.

## Repository layout

```text
src/observa/             FastAPI app, API routes, models, storage, workers
src/alembic/             Relational database migrations
web/                     React frontend
web/src/features/        UI pages grouped by product area
web/src/lib/api/         Typed frontend API resource functions
web/src/lib/mock-data.ts Seeded frontend sample data
tests/                   Backend tests
```

## Development checks

Frontend (run from `web/`):

```bash
npm run typecheck
npm run lint
npm run build
```

Backend (run from the repository root after installing the dev group):

```bash
uv run pytest
uv run ruff check src tests
uv run pyright
```
