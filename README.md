# Enterprise AI Incident Assistant

An AI-powered platform that helps IT professionals investigate, diagnose and resolve technical incidents. It draws on historical incidents, technical documentation, operational runbooks and enterprise tools.

> **Status:** Phase 1 — Application Foundation, complete and released as `v0.1.0`.
> No AI features are implemented yet. This phase establishes the full-stack foundation they will be built on. See [CHANGELOG.md](CHANGELOG.md).

### Phase 1 progress

- [x] T1 Project Setup
- [x] T2 Backend foundation
- [x] T3 Frontend foundation
- [x] T4 Database integration
- [x] T5 Application layout & UI components
- [x] T6 Incident management API
- [x] T7 Incident management UI
- [x] T8 Containerization
- [x] T9 CI hardening, docs & release v0.1.0

## Goals

This is a portfolio project that applies AI engineering practices to a realistic enterprise problem. The planned capabilities are:

- **Retrieval-Augmented Generation (RAG)** over incidents, documentation and runbooks
- **Embeddings and semantic search** backed by a vector database
- **LLM integration and orchestration**
- **Model Context Protocol (MCP)** for connecting to enterprise tools
- **AI security, ethics and privacy** (prompt-injection defenses, data protection)
- **Model evaluation** of answer quality and retrieval accuracy
- **LLMOps and observability** (latency, cost, quality metrics)

## Tech Stack

| Layer          | Technologies                                                  |
| -------------- | ------------------------------------------------------------- |
| Frontend       | React, TypeScript, Vite, React Router, TanStack Query         |
| Backend        | Python 3.12, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic       |
| Database       | PostgreSQL                                                    |
| Infrastructure | Docker, Docker Compose, GitHub Actions                        |
| Testing        | Pytest, HTTPX, Ruff                                           |

## Architecture

The application is a **modular monolith**: a single deployable backend organized into clearly separated layers (API, services, data access). It is designed so that AI components (LLM providers, vector stores, MCP) can be added later without major structural changes.

- Conventions and layering rules: [docs/architecture.md](docs/architecture.md)
- Architecture Decision Records: [docs/adr/](docs/adr/)

## Repository Structure

```text
.
├── .github/workflows/   # CI: backend, frontend and Docker jobs
├── backend/             # FastAPI application, Alembic migrations, tests, seed script
├── frontend/            # React + Vite application
├── docs/                # Architecture conventions and ADRs
├── compose.yaml         # Local development stack (db, backend, frontend)
├── .env.example         # Template for the root .env read by Docker Compose
├── CHANGELOG.md
├── PLAN.md              # Phase 1 plan and backlog
└── README.md
```

Directories are added as the tasks that need them are implemented.

## Roadmap

| Phase | Focus                                                          | Status      |
| ----- | -------------------------------------------------------------- | ----------- |
| 1     | Application foundation (frontend, backend, database, CI)       | Done (`v0.1.0`) |
| 2+    | Knowledge ingestion, embeddings and semantic search            | Planned     |
|       | RAG-based incident analysis                                    | Planned     |
|       | MCP integration with enterprise tools                          | Planned     |
|       | AI security playground                                         | Planned     |
|       | Model evaluation, LLMOps and observability                     | Planned     |

The detailed Phase 1 backlog is in [PLAN.md](PLAN.md).

## Getting Started

There are two ways to run the application:

- **Docker Compose (recommended):** the whole stack in containers. You only need Docker.
- **On the host:** the backend and frontend run natively, and only PostgreSQL runs in Docker. Use this for debugging and IDE integration. Setup is in [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md).

### Prerequisites

- Docker with Docker Compose v2 (Docker Desktop on Windows and macOS)
- Git
- For running on the host only: Python 3.12 and Node.js 24

### Setup

```powershell
git clone https://github.com/pancholiu/Enterprise-AI-incidents.git
cd Enterprise-AI-incidents
copy .env.example .env       # on macOS or Linux: cp .env.example .env
```

Edit `.env` and set `POSTGRES_PASSWORD` to a local-only password made of letters and digits. Compose reads only this root `.env`. The other variables are documented in [.env.example](.env.example).

### Run

```powershell
docker compose up --build
```

This starts PostgreSQL, then the backend (which applies the database migrations before it starts), then the frontend. Each service waits until the one before it is healthy.

| Service  | URL                    | Notes                                                    |
| -------- | ---------------------- | -------------------------------------------------------- |
| Frontend | http://localhost:5173  | The application                                          |
| Backend  | http://localhost:8000  | `/health`, `/ready`, `/api/v1/...`                       |
| API docs | http://localhost:8000/docs | Only with `DOCS_ENABLED=true` in `.env`              |
| Database | `127.0.0.1:5432`       | Port set by `POSTGRES_PORT`; reachable from this machine only |

Load sample incidents (optional). They are protected from deletion:

```powershell
docker compose exec backend python scripts/seed_incidents.py
```

Source folders are bind-mounted, so backend and frontend changes reload without rebuilding. Other useful commands:

```powershell
docker compose ps                # service health
docker compose logs -f backend   # follow a service's logs
docker compose down              # stop; the database is kept
docker compose down -v           # stop and delete the database volume
```

### Test

The backend has unit tests and integration tests against PostgreSQL. The frontend is checked with linting, type checking and a production build. Run them from the host:

```powershell
# Backend: from backend/, with its virtual environment active (see backend/README.md)
ruff check .
ruff format --check .
pytest                     # unit tests; integration tests also run when TEST_DATABASE_URL is set

# Frontend: from frontend/
npm ci
npm run lint
npm run typecheck
npm run build
```

[CI](.github/workflows/ci.yml) runs these checks on every push and pull request to `main` and `phase/**`. It also builds the Docker images and smoke-tests the Compose stack.

### Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `required variable POSTGRES_PASSWORD is missing a value` | The root `.env` is missing or has no password. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD`. |
| `port is already allocated` for 5432, 8000 or 5173 | Something else uses the port, often host dev servers or a local PostgreSQL. Stop host `uvicorn` and `npm run dev`. For the database, set another `POSTGRES_PORT` in `.env` (for example `5433`). |
| Backend logs show `password authentication failed` | The password is applied only when the database volume is first created. Restore the old password in `.env`, or delete the volume and its data with `docker compose down -v`. |
| The sidebar shows `offline` | The backend is not running or not healthy yet. Check `docker compose ps` and `docker compose logs backend`. A CORS mismatch also shows as `offline`: the frontend must be opened at `http://localhost:5173`. |
| `/ready` returns `503` | The backend cannot reach the database. Check that `db` is healthy in `docker compose ps`. The response intentionally contains no error details; they are in the backend logs. |
| The frontend fails after a dependency change | The container keeps its own `node_modules`. Recreate it: `docker compose up --build --renew-anon-volumes frontend`. |
| Code changes do not reload | Make sure the change is inside a mounted folder (`backend/app`, `backend/alembic`, `backend/scripts` or `frontend/`). Changes to `backend/pyproject.toml` or a Dockerfile need `docker compose up --build`. |
| `/docs` returns `404` | API docs are off by default. Set `DOCS_ENABLED=true` in `.env` and restart: `docker compose up -d backend`. |
| The backend exits at start with `no such file or directory` or `$'\r': command not found` | `docker-entrypoint.sh` was checked out with CRLF line endings. The repository enforces LF through `.gitattributes`; run `git config core.autocrlf false` and check out again. |

Troubleshooting for running on the host is in [backend/README.md](backend/README.md#troubleshooting).

## License

To be defined.
