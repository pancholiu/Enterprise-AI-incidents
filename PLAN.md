# Enterprise AI Incident Assistant — Phase 1 Kickoff Plan (v0.1.0)

## Context
The user (Senior Salesforce Engineer → AI Engineer) is building a portfolio app, **Enterprise AI Incident Assistant**, themselves, with Claude acting as architect/mentor. Phase 1 sets up the full-stack foundation (React/Vite ⇄ FastAPI ⇄ PostgreSQL, Docker Compose, CI) with no AI features yet. This plan covers the kickoff review, the Phase 1 backlog, the Git strategy, and detailed instructions for **Task 1: Project Setup only**. After that task Claude stops and waits for confirmation.

**Environment found:** workspace `Enterprise-AI-incidents/` is empty and not a Git repo. Installed: Git 2.50, Docker 29.6 with Compose v5.2, Node 24.16 with npm 11, Python 3.12.5, gh 2.96. Windows 11.
**Scope update (2026-11-30):** Phase 1 must deliver a *functional* application, not just a technical foundation. Incident management was added as two tasks: **T6 Incident API** and **T7 Incident UI**. Containerization and Release were renumbered to T8 and T9.

**Decisions confirmed:** the repo root is the current folder (the GitHub repo can still be named `enterprise-ai-incident-assistant`). Python deps use **pip + venv** with `pyproject.toml`. The GitHub repo will be created at the end of Task 1.

---

## 1. Requirements review: architectural concerns
1. **Windows line endings (high risk).** CRLF breaks shell entrypoints and Dockerfiles inside Linux containers. Fix: commit `.gitattributes` with `* text=auto eol=lf` as the first file.
2. **Hot reload with Docker on Windows.** File-change events often don't reach containers through bind mounts. Fix (Task 8): set Vite `server.watch.usePolling` and uvicorn `--reload`, and give `node_modules` an anonymous volume.
3. **Probe endpoints placement.** `/health` (liveness, no DB access) and `/ready` (readiness, runs `SELECT 1`) stay **unversioned at the root**. They are infrastructure contracts. Only business APIs live under `/api/v1`. The spec already does this correctly; keep it that way.
4. **Information leakage.** `/ready` returns only `{"status":"ready|not_ready","checks":{"database":"ok|unavailable"}}`. It never returns exception text. The global handler logs details server-side with a request ID and returns a generic error envelope.
5. **Sync vs async SQLAlchemy.** Recommendation: **sync SQLAlchemy 2.0 + psycopg 3** for Phase 1. Async SQLAlchemy complicates Alembic and test fixtures for little gain right now. FastAPI already runs sync endpoints in a threadpool, and future LLM calls can still be async. psycopg 3 supports async later without changing the driver.
6. **Pinecone vs pgvector (flag for Phase 2).** We already run Postgres, so pgvector could avoid a second vector store. No action now. Decide in Phase 2 behind a small `VectorStore` interface.
7. **Single source of truth for the app version.** `APP_VERSION` comes from settings (default taken from `pyproject.toml`). `/api/v1/info` and the frontend both read it, so they cannot drift.
8. **CI should not wait until Day 7.** Add a minimal backend CI workflow in Task 2 and extend it per task. This follows the spec's "tests progressively" rule.

## 2. Stack validation and recommended adjustments
The stack is sound and appropriately lightweight. Each addition below is a single, justified dependency:

| Addition | Where | Justification |
|---|---|---|
| `pydantic-settings` | backend | Typed, validated env config. It is the official Pydantic package for settings. |
| `psycopg[binary]` (v3) | backend | PostgreSQL driver for SQLAlchemy and Alembic. |
| `uvicorn[standard]` | backend | ASGI server; FastAPI does not run without one. |
| `ruff` (dev) | backend | Linter and formatter in one tool. Replaces flake8, isort and black. |
| `pytest-cov` (dev, optional) | backend | Coverage reporting for the portfolio README badge. |
| Oxlint (Vite template default) | frontend | Comes with the template, so nothing extra to justify. |

Things to **avoid** in Phase 1:
- Tailwind or UI kits (MUI, Chakra). Use plain CSS with **CSS custom properties as design tokens** plus CSS Modules. Light mode later is just another token set (`[data-theme="light"]`).
- structlog. Use stdlib `logging` with a small JSON formatter.
- Axios. Use a typed `fetch` wrapper.
- Vitest. Defer it until there is real frontend logic; `tsc` + Oxlint + build is enough for Phase 1.

**License:** recommend MIT for a public portfolio repo (the user decides).

## 3. Phase 1 backlog (ordered)

Each task is a GitHub Issue in the "Phase 1" GitHub Project. `<N>` is the task's issue number.

| # | Task | Depends on | Branch |
|---|---|---|---|
| T1 | Project Setup | — | `<N>/chore/project-setup` |
| T2 | Backend foundation | T1 | `<N>/feat/backend-foundation` |
| T3 | Frontend foundation | T2 (API contract) | `<N>/feat/frontend-foundation` |
| T4 | Database integration | T2 | `<N>/feat/database-setup` |
| T5 | Application layout & UI components | T3 | `<N>/feat/app-layout` |
| T6 | Incident management API | T4 | `<N>/feat/incident-api` |
| T7 | Incident management UI | T5, T6 | `<N>/feat/incident-ui` |
| T8 | Containerization | T2–T7 | `<N>/feat/docker-compose` |
| T9 | CI hardening, docs & release v0.1.0 | T1–T8 | `<N>/chore/release-v0.1.0` |

**Acceptance criteria per task**

**T1 – Project Setup**
- Git repo initialized on `main` with LF normalization.
- `.gitignore`, `.gitattributes`, `.editorconfig`, `README.md`, `docs/architecture.md`, `docs/adr/0001-modular-monolith.md` (and optionally `LICENSE`) are committed.
- No secrets are committed and `.env` is ignored. GitHub repo created and pushed.

**T2 – Backend foundation**
- FastAPI app factory (`create_app()`) with typed `Settings` (pydantic-settings) that fails fast on invalid config.
- JSON structured logging with a request ID.
- Global exception handlers returning `{"error":{"code","message","request_id"}}`.
- CORS origins come from an env list.
- Working endpoints: `GET /health` and `GET /api/v1/info` (name, version, environment; no secrets).
- OpenAPI available at `/docs`, which can be disabled in production.
- Pytest + HTTPX tests for health, info and settings validation pass. `ruff check` is clean.
- Minimal GitHub Actions backend job is green.
- `.env.example` is introduced.

**T3 – Frontend foundation**
- Vite React-TS app with React Router (5 routes) and a TanStack Query provider. Routes: `/` (Overview), `/incidents` (list), `/incidents/new` (create), `/incidents/:id` (detail), `/incidents/:id/edit` (edit).
- Typed API client reading `VITE_API_BASE_URL`.
- Connectivity indicator polls `/health` and shows online, degraded or offline.
- `npm run lint`, `tsc --noEmit` and `npm run build` pass, and CI has a frontend job.

**T4 – Database integration**
- Postgres service in Compose with a named volume.
- SQLAlchemy engine and `get_db` session dependency.
- Alembic initialized, `env.py` reads the URL from Settings, baseline (empty) migration applied.
- `GET /ready` returns 200 when the DB is reachable and 503 otherwise.
- Tests: readiness with a dependency override (unit) plus a real-DB connectivity test (integration, Postgres service in CI).

**T5 – Layout & UI**
- Design tokens (navy #0F172A, slate #1E293B, blue #2563EB, teal #14B8A6, white #F8FAFC) defined as CSS variables, with dark mode as the default.
- Responsive persistent sidebar that collapses on mobile.
- 5 placeholder pages (one per T3 route) with meaningful copy.
- Reusable `PageHeader`, `Card`, `LoadingState`, `ErrorState`, `EmptyState` and `StatusBadge` components.
- The Overview page shows `/api/v1/info` and `/ready` status.

**T6 – Incident management API**
- `Incident` SQLAlchemy model with these fields, plus an Alembic migration:
  - `id` (UUID)
  - `title`
  - `description`
  - `severity` (`low | medium | high`)
  - `status` (`open | investigating | resolved`)
  - `affected_service`
  - `created_at`, `updated_at`, `resolved_at`
- Endpoints under `/api/v1/incidents`:
  - `POST`: create
  - `GET`: list, paginated and filterable by `status` and `severity`
  - `GET /{id}`: detail, returning `404` in the standard error envelope
  - `PATCH /{id}`: update. Moving to `resolved` sets `resolved_at`.
- Layering: router → `IncidentService` → model. Routers use Pydantic schemas only.
- No `DELETE`. Incidents are closed, not removed, because incident history is the RAG source in Phase 2. *(Superseded in T7, 2026-12-12: `DELETE` was added, but the seeded sample history is protected and cannot be deleted. See T7.)*
- The OpenAPI docs at `/docs` describe every incident endpoint, including the error responses. This is the contract T7 builds on.
- Tests: service unit tests plus API integration tests against PostgreSQL. `ruff check` is clean and CI is green.

**T6 design decisions (confirmed 2026-12-10)**
1. **Validation error details.** `ErrorDetail` gets an optional `details: [{field, message}]` list, built only from Pydantic's `loc` and `msg`, never from `input`. T7 uses it to show field-level errors.
2. **Pagination.** `limit`/`offset` query params. The response is `{items, total, limit, offset}`. Default `limit` 20, max 100. Order is `created_at DESC, id DESC` so pages are stable.
3. **Enums.** `StrEnum` in Python. Stored as `VARCHAR` with a named `CHECK` constraint (not a native PostgreSQL `ENUM`, which is awkward to alter in migrations).
4. **`resolved_at` rules.** Moving to `resolved` sets it. `resolved` → `resolved` keeps the original value. Reopening (`resolved` → anything else) clears it. Clients never set it directly. The rule is a pure function so it can be unit-tested without a database.
5. **PATCH semantics.** Only the fields sent are applied (`exclude_unset`). An explicit `null` on a required field returns 422. An empty body is a no-op that returns the current incident.
6. **Timestamps and IDs.** `timestamptz` columns. `created_at`/`updated_at` use `server_default=now()`, and `updated_at` also uses `onupdate`. UUIDs are generated in the app with `uuid4`.
7. **Integration test isolation.** Override `get_db` with a session bound to an outer connection-level transaction using `join_transaction_mode="create_savepoint"`. Service commits become savepoints, and everything rolls back after each test.

**T6 implementation stages** (one commit each)
1. Model and migration: `app/models/incident.py`, import `app.models` in `alembic/env.py`, autogenerate and review the migration, verify upgrade → downgrade → upgrade.
2. Error envelope extension: the `details` field and `IncidentNotFoundError` (404, `incident_not_found`), with unit tests.
3. Schemas: `IncidentCreate`, `IncidentUpdate`, `IncidentRead`, `IncidentPage`, with field limits and unit tests.
4. `IncidentService`: create, get, list, update, plus the `resolved_at` rule and a `get_incident_service` dependency, with unit tests.
5. Router: `/api/v1/incidents` endpoints with documented 404/422 responses, plus unit API tests using a fake service.
6. Integration tests against PostgreSQL using the isolation from decision 7.
7. Contract review in `/docs`, `backend/README.md` endpoints, and the status sync.

**T7 – Incident management UI**
- TypeScript types and API functions for `/api/v1/incidents`, matching the T6 contract.
- TanStack Query hooks for the incident list, detail, create and update. Mutations invalidate the list and the detail cache.
- Incidents list page:
  - severity and status shown with `StatusBadge`
  - filters by `status` and `severity`
  - pagination
  - loading, empty and error states
- Incident detail page: shows every field and lets the user change the status.
- Create/edit form: client-side validation, with API validation errors shown in a readable form.
- Delete (added 2026-12-12): `DELETE /api/v1/incidents/{id}` removes an incident permanently (`204`). Incidents with `is_protected` (the seeded sample history) are refused with `409 incident_protected`. The detail page asks for confirmation and explains why protected incidents cannot be deleted.
- Built only with the T5 components and design tokens. No new UI dependencies.
- `npm run lint`, `tsc --noEmit` and `npm run build` pass, and the CI frontend job is green.

**T8 – Containerization**
- Backend Dockerfile (python:3.12-slim, non-root user) and frontend Dockerfile (node:24-alpine, dev target).
- `docker compose up --build` starts all 3 services.
- Healthchecks are set: `pg_isready` and a backend `/health` probe, with `depends_on: condition: service_healthy`.
- Migrations run on backend start.
- Hot reload works on Windows.
- Only `.env` holds secrets.

**T9 – Release**
- CI covers backend lint and tests with a Postgres service, frontend lint, typecheck and build, and a Docker build check, all green.
- README has setup, run, test and troubleshooting sections.
- `CHANGELOG.md` is added.
- Annotated tag `v0.1.0` and a GitHub Release are created.
- The Definition of Done checklist is verified.

**T9 decisions (2026-12-13)**
1. **Docker CI job.** Besides building the images, it starts the stack with `docker compose up --wait` and checks `/health`, `/ready` and the frontend. A build alone would miss a broken entrypoint or a migration that fails on startup. It uses `POSTGRES_PASSWORD` from the job environment, so no `.env` file is created in CI.
2. **Concurrency and timeouts.** A new push cancels the superseded run on the same ref, and each job times out after 15 minutes instead of the 6-hour default.
3. **Versions.** `frontend/package.json` moves from `0.0.0` to `0.1.0` to match `backend/pyproject.toml`. The backend version stays the single source shown by `/api/v1/info`.
4. **Status before the tag.** The docs say "released as `v0.1.0`" in the commit that gets tagged, so the tagged README is correct. The tag and GitHub Release follow immediately after the phase merge.

### Phase 1 Definition of Done

Checked before the phase PR into `main` is merged:

- [ ] Every Phase 1 issue (T1–T9) has a merged PR into `phase/1-foundation`.
- [ ] CI is green on `phase/1-foundation`: `backend`, `frontend` and `docker` jobs.
- [ ] Branch protection on `main` and `phase/*` requires the three CI checks.
- [ ] From a fresh clone, `copy .env.example .env`, setting `POSTGRES_PASSWORD` and `docker compose up --build` gives a working app at http://localhost:5173 with `/ready` returning `200`.
- [ ] An incident can be created, listed, filtered, viewed, edited, resolved, reopened and deleted from the UI; a seeded incident cannot be deleted.
- [ ] `ruff check .`, `ruff format --check .` and `pytest` (with `TEST_DATABASE_URL`) pass in `backend/`; `npm run lint`, `npm run typecheck` and `npm run build` pass in `frontend/`.
- [ ] No secrets are tracked: `git ls-files` shows only `.env.example` files, and `git check-ignore .env` prints `.env`.
- [ ] Error responses use the envelope and leak no internals; `/ready` returns no error details.
- [ ] Docs match the code: README (setup, run, test, troubleshooting), `backend/README.md`, `frontend/README.md`, `docs/architecture.md`, `CHANGELOG.md`.
- [ ] Status is synced everywhere (`CLAUDE.md`, `README.md`, `CHANGELOG.md`).
- [ ] The app version is `0.1.0` in `backend/pyproject.toml` and `frontend/package.json`, and `/api/v1/info` reports it.

### Release steps (developer)

```powershell
# 1. Phase PR into main (merge commit), listing every issue
gh pr create --base main --head phase/1-foundation --title "Phase 1: Application Foundation (v0.1.0)" `
  --body "Closes #1`nCloses #2`nCloses #3`nCloses #4`nCloses #5`nCloses #6`nCloses #7`nCloses #10`nCloses #11"
# 2. After merging, tag main and publish the release
git switch main; git pull
git tag -a v0.1.0 -m "v0.1.0: Phase 1, Application Foundation"
git push origin v0.1.0
gh release create v0.1.0 --title "v0.1.0: Application Foundation" --notes-file <file with the 0.1.0 section of CHANGELOG.md>
```

## 4. Branching and commit strategy
- **Phase branches with task branches**:
  - `phase/1-foundation` is created from `main`.
  - Each task branch `<issue-number>/<type>/<short-description>` is created from the phase branch and squash-merged back into it via PR.
  - When all Phase 1 issues are done, `phase/1-foundation` merges into `main` with a merge commit, and `main` is tagged `v0.1.0`.
- **GitHub Projects and Issues:** one GitHub Project per phase, one Issue per task (with its acceptance criteria as a checklist). Task PRs use `Refs #<issue-number>`. The phase PR into `main` uses `Closes #<issue-number>` for every issue, because GitHub only auto-closes issues on merges into the default branch.
- **CI** must run on PRs targeting both `main` and `phase/**`.
- **Conventional Commits** (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `ci:`, `refactor:`), optionally scoped (`feat(api): add readiness endpoint`). This enables an auto-generated changelog later.
- After T2 adds CI, turn on **branch protection** on `main` and `phase/*` that requires the CI checks to pass.
- Release: semantic version tag `v0.1.0` (annotated) plus a GitHub Release with notes taken from `CHANGELOG.md`.

---

## 5. Task 1 — Project Setup: detailed instructions

**Step 0 (Claude, right after approval):** copy this full plan verbatim to `PLAN.md` at the repo root (requested by the user so the plan persists outside chat history). It gets committed with the bootstrap commit, and the README links to it.

The user runs these steps; Claude reviews each file afterward. Execution happens only after plan approval.

**Step 1: Initialize the repository**
```powershell
git init -b main
git config core.autocrlf false   # let .gitattributes control line endings
```
Why: `main` is the modern default. Turning off autocrlf avoids conflicts with the `.gitattributes` rules on Windows.

**Step 2: `.gitattributes`.** Enforce LF everywhere, keep CRLF for `*.ps1`/`*.bat`, and mark images as `binary`. Why: Linux containers and CI need LF (concern #1).

**Step 3: `.editorconfig`.** Use UTF-8, LF, final newline, trimmed trailing whitespace, 4 spaces for `*.py`, and 2 spaces for TS/JSON/YAML/CSS/MD. Why: consistent formatting across editors before any linter exists.

**Step 4: `.gitignore`** (one root file, with sections). It must include `.env` and `.env.*` but keep `!.env.example`. Sections:
- Python: `__pycache__/`, `.venv/`, `*.egg-info/`, `.pytest_cache/`, `.ruff_cache/`, `.coverage`, `htmlcov/`
- Node: `node_modules/`, `dist/`, `*.log`
- IDE and OS: `.vscode/*` (except `extensions.json`), `.idea/`, `.DS_Store`, `Thumbs.db`
- Docker and Claude: `*.local.*`, `.claude/settings.local.json`

Why: security by design. Secrets are ignored before any exist.

**Step 5: `README.md` skeleton.** Sections:
- Title and one-line pitch
- Project status (Phase 1 – Foundation, in progress)
- Goals and the planned AI capabilities (RAG, embeddings, MCP, evaluation, LLMOps)
- Tech stack table
- Architecture overview (link to `docs/architecture.md`)
- Repository structure
- Roadmap by phase
- Getting Started (placeholder "available from v0.1.0")
- License

Why: recruiters read the README first, so it should look intentional from commit one.

**Step 6: `docs/architecture.md`**, the conventions document. Contents:
- Modular monolith layering: `api` → `services` → `db/models`, with schemas at the boundary.
- Dependency rule: routers never touch the ORM directly.
- Naming: snake_case for Python and kebab-case for files; PascalCase for React components; `*.schemas.py` vs `models`.
- API conventions: `/api/v1` prefix, plural nouns, the error envelope shape, unversioned probes.
- Configuration via env only (12-factor).
- Error handling and logging policy (never leak internals).
- Testing conventions (`tests/unit`, `tests/integration`).
- Git conventions (branching, Conventional Commits).

**Step 7: `docs/adr/0001-modular-monolith.md`**, a short Architecture Decision Record (Context / Decision / Consequences). Why: ADRs are a strong senior-level portfolio signal and record why microservices were rejected. Later ADRs will cover sync SQLAlchemy and the vector store choice.

**Step 8 (optional): `LICENSE`** (MIT).

Do **not** create `backend/`, `frontend/`, `.github/` or `.env.example` yet. They arrive with the tasks that need them, per the spec's "no empty directories" rule.

**Step 9: First commit and remote**
```powershell
git add .
git status          # verify: no .env, nothing unexpected
git commit -m "chore: initialize repository with conventions and documentation"
gh repo create enterprise-ai-incident-assistant --public --source=. --remote=origin --push
```
(Use `--private` until v0.1.0 if preferred; the history is preserved either way.)

**Task 1 acceptance criteria**
- `git log` shows one Conventional Commit on `main`.
- `git ls-files --eol` shows `i/lf` for text files.
- `git check-ignore .env` prints `.env`.
- README renders correctly on GitHub; `docs/architecture.md` and ADR-0001 exist.
- The remote `origin` points to GitHub and `main` is pushed.

## Verification (for Task 1)
```powershell
git status; git log --oneline
git ls-files --eol
New-Item .env -ItemType File; git check-ignore -v .env; Remove-Item .env
gh repo view --web
```
Then **stop and wait for the user's confirmation** before starting T2 (Backend foundation).
