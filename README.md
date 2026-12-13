# Enterprise AI Incident Assistant

An AI-powered platform that helps IT professionals investigate, diagnose and resolve technical incidents. It draws on historical incidents, technical documentation, operational runbooks and enterprise tools.

> **Status:** Phase 1 — Application Foundation (in progress, targeting `v0.1.0`).
> No AI features are implemented yet. This phase establishes the full-stack foundation they will be built on.

### Phase 1 progress

- [x] T1 Project Setup
- [x] T2 Backend foundation
- [x] T3 Frontend foundation
- [x] T4 Database integration
- [x] T5 Application layout & UI components
- [x] T6 Incident management API
- [x] T7 Incident management UI
- [x] T8 Containerization
- [ ] T9 CI hardening, docs & release v0.1.0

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
├── backend/      # FastAPI application (Phase 1, T2)
├── frontend/     # React + Vite application (Phase 1, T3)
├── docs/         # Architecture documentation and ADRs
├── PLAN.md       # Phase 1 plan and backlog
└── README.md
```

Directories are added as the tasks that need them are implemented.

## Roadmap

| Phase | Focus                                                          | Status      |
| ----- | -------------------------------------------------------------- | ----------- |
| 1     | Application foundation (frontend, backend, database, CI)       | In progress |
| 2+    | Knowledge ingestion, embeddings and semantic search            | Planned     |
|       | RAG-based incident analysis                                    | Planned     |
|       | MCP integration with enterprise tools                          | Planned     |
|       | AI security playground                                         | Planned     |
|       | Model evaluation, LLMOps and observability                     | Planned     |

The detailed Phase 1 backlog is in [PLAN.md](PLAN.md).

## Getting Started

Requires Docker with Compose v2. Full setup, test and troubleshooting instructions will be available with release `v0.1.0`.

```powershell
copy .env.example .env       # then set POSTGRES_PASSWORD
docker compose up --build    # PostgreSQL, backend (runs migrations) and frontend
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000 (`/health`, `/ready`, `/api/v1/...`)
- Optional sample data: `docker compose exec backend python scripts/seed_incidents.py`

Source code is bind-mounted, so backend and frontend changes reload without rebuilding.

## License

To be defined.
