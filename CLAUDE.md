# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

**Enterprise AI Incident Assistant** is a portfolio application. It helps IT professionals investigate, diagnose and resolve technical incidents using historical incidents, technical documentation, runbooks and enterprise tools.

The long-term goal is to demonstrate AI engineering skills: RAG, embeddings, vector search, LLM orchestration, MCP, AI security, model evaluation and LLMOps.

- **Current phase:** Phase 1, Application Foundation, complete (release `v0.1.0`). No AI features yet. Phase 2 starts only after the release is validated.
- **Plan and backlog:** [docs/phase-2-plan.md](docs/phase-2-plan.md)
- **Architecture and conventions:** [docs/architecture.md](docs/architecture.md)

## Current status

- [x] T1 Project Setup
- [x] T2 Backend foundation
- [x] T3 Frontend foundation
- [x] T4 Database integration
- [x] T5 Application layout & UI components
- [x] T6 Incident management API
- [x] T7 Incident management UI
- [x] T8 Containerization
- [x] T9 CI hardening, docs & release v0.1.0

**Status sync rule:** whenever a stage or phase status changes, update **every** place that shows status, in the same change:

1. `CLAUDE.md`: this "Current status" checklist and the "Current phase" line.
2. `README.md`: the "Status" banner, the "Phase 1 progress" checklist and the "Roadmap" table.
3. `CHANGELOG.md`: a release adds its version section; other notable changes go under `[Unreleased]`.

When a new status location is added, add it to this list.

## Working agreement

- The developer writes the code. Claude acts as a senior architect and mentor: explain decisions and trade-offs, review critically, and challenge unnecessary complexity.
- Work on **one backlog stage at a time**. Give acceptance criteria, then **wait for confirmation** before starting the next stage.
- Do not start Phase 2 until Phase 1 is completed and validated.
- **Claude never commits, pushes, tags or creates remotes.** The developer owns all Git history. Claude may suggest Conventional Commit messages and review staged changes.
- Inspect existing files and conventions before modifying anything. Do not overwrite functionality or make major architectural changes without discussing them first.
- Every new dependency must be justified (its purpose and why the existing stack is not enough).

## Non-negotiables

- All source code, documentation and UI text are in **English**.
- Never commit secrets. Configuration comes from environment variables; only `.env.example` is versioned.
- `/health` and `/ready` are unversioned. Business APIs live under `/api/v1`.
- API errors use a consistent envelope and never leak exception details, credentials or infrastructure information.
- Modular monolith: no microservices, Kubernetes or premature abstractions.
- Commits follow Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `ci:`, `refactor:`).
- Each phase is a GitHub Project and each stage is a GitHub Issue.
- Branch model (details in [docs/architecture.md](docs/architecture.md#9-git-workflow)):
  - Phase branch `phase/<number>-<theme>` (e.g. `phase/1-foundation`), created from `main`.
  - Stage branches `<issue-number>/<type>/<short-description>` (e.g. `12/feat/backend-foundation`), created from the phase branch and squash-merged back into it via PR with `Refs #<issue-number>`.
  - When every issue in the phase is done, the phase branch merges into `main` (merge commit) via a PR listing `Closes #...` for each issue. Then `main` is tagged.

## Stack

- **Frontend:** React, TypeScript, Vite, React Router, TanStack Query. Styling uses plain CSS with design tokens (CSS custom properties).
- **Backend:** Python 3.12, FastAPI, Pydantic, pydantic-settings, SQLAlchemy 2.0 (sync) with psycopg 3, Alembic. Dependencies are managed with pip + venv and `pyproject.toml`.
- **Database:** PostgreSQL.
- **Infrastructure:** Docker Compose, GitHub Actions.
- **Testing:** Pytest, HTTPX, Ruff.

## Commands

Add commands here only once they exist and work.

### Infrastructure

Run from the repository root. Requires a root `.env` copied from `.env.example`.

```powershell
docker compose up --build        # full stack: db, backend (migrates on start) :8000, frontend :5173
docker compose up -d db          # only PostgreSQL on 127.0.0.1:5432 (for running the apps on the host)
docker compose ps                # check service health
docker compose logs -f backend   # follow a service's logs
docker compose exec backend python scripts/seed_incidents.py   # seed sample incidents
docker compose up --build --renew-anon-volumes frontend        # after changing frontend dependencies
docker compose down              # stop (data kept); `down -v` also deletes the volume
```

The containers read only the root `.env`, never `backend/.env` or `frontend/.env`. Stop host dev servers first: the stack uses ports 8000 and 5173.

### Backend

Run from `backend/` with the virtual environment activated. Setup and configuration: [backend/README.md](backend/README.md).

```powershell
pip install -e ".[dev]"          # install with dev tools
uvicorn app.main:app --reload    # run on http://localhost:8000
pytest                           # tests
pytest --cov=app                 # tests with coverage
pytest -m integration            # integration tests (need TEST_DATABASE_URL)
alembic upgrade head             # apply migrations
alembic current                  # show the applied revision
alembic downgrade -1             # revert the last migration
ruff check .                     # lint
ruff format --check .            # check formatting (`ruff format .` applies it)
```

### Frontend

Run from `frontend/`. Setup and configuration: [frontend/README.md](frontend/README.md).

```powershell
npm ci               # install from the lockfile
npm run dev          # run on http://localhost:5173
npm run lint         # lint (Oxlint)
npm run typecheck    # type check (tsc -b)
npm run build        # type check and production build
```
