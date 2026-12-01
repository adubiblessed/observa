# Observa

## Install and run the web app

Requirements: Node.js and npm.

```bash
cd web
npm install
npm run dev
```

Open <http://localhost:5173>. The web app uses sample data by default and can
run without the backend.

To create and preview a production build:

```bash
npm run build
npm run preview
```

## Install and run the backend

Requirements: Python 3.13+, `uv`, and PostgreSQL. Start PostgreSQL, then from
the repository root:

```bash
uv sync --group dev
cp .env.example .env
```

Update `.env` with your local PostgreSQL connection details. For example:

```dotenv
ENVIRONMENT=dev
DATABASE_BACKEND=postgres
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=observa
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

Apply migrations and start the API:

```bash
uv run alembic -c src/alembic.ini upgrade head
uv run uvicorn observa.main:app --app-dir src --reload --host 0.0.0.0 --port 8000
```

The API listens on <http://localhost:8000>; development API docs are at
<http://localhost:8000/docs>.

To point the web app at the API, set `VITE_USE_MOCK=false` in
`web/.env.local`. The Vite development server proxies API requests to port
8000.

For the current implementation, project status, and known gaps, see
[`PROJECT_STATUS.md`](PROJECT_STATUS.md). Configuration variables are listed
in [`.env.example`](.env.example).
