# Architecture and Conventions

This document describes how the Enterprise AI Incident Assistant is structured and the conventions all code must follow. Significant decisions are recorded as ADRs in [adr/](adr/).

## 1. Architectural style

The system is a **modular monolith** (see [ADR-0001](adr/0001-modular-monolith.md)):

- One backend service (FastAPI), one frontend application (React), one database (PostgreSQL).
- Modules are separated by responsibility inside the codebase, not by network boundaries.
- External AI providers (LLMs, vector stores, MCP servers) will be accessed through small, dedicated service classes, so a provider can be replaced without touching the API layer.

Avoid microservices, Kubernetes, and abstractions introduced "just in case". An abstraction is justified when there is a second implementation or a concrete testing need.

## 2. Backend layering

```text
backend/app/
├── api/v1/     # HTTP layer: routers, request/response handling
├── core/       # Configuration, logging, error handling, security helpers
├── db/         # Engine, session management, base model
├── models/     # SQLAlchemy ORM models
├── schemas/    # Pydantic request/response models (the API contract)
├── services/   # Business logic
└── main.py     # Application factory: create_app()
```

**Dependency rules**

- `api` → `services` → `db` / `models`. Dependencies point inward only.
- Routers never access the ORM or the database session directly. They call services.
- Routers receive and return **schemas**, never ORM models.
- Services do not import FastAPI. They stay framework-independent and unit-testable.
- Dependencies (settings, database sessions, services) are provided through FastAPI's `Depends`, so tests can override them.

## 3. Frontend structure

```text
frontend/src/
├── api/         # Typed fetch wrapper and endpoint functions
├── components/  # Reusable, presentational UI components
├── hooks/       # Custom hooks (e.g. TanStack Query wrappers)
├── layouts/     # Application shell (sidebar + main content)
├── pages/       # One component per route
├── routes/      # Route definitions
├── styles/      # Design tokens and global styles
└── types/       # Shared TypeScript types
```

- Server state (data from the API) is managed with **TanStack Query**. UI-only state uses React state.
- Components do not call `fetch` directly. They use functions from `api/` through hooks.
- Styling uses plain CSS with **design tokens** (CSS custom properties) and CSS Modules. Dark mode is the default. Light mode will be a second token set.

## 4. Naming conventions

| Element                         | Convention         | Example                     |
| ------------------------------- | ------------------ | --------------------------- |
| Python modules, functions, vars | `snake_case`       | `get_app_info()`            |
| Python classes                  | `PascalCase`       | `Settings`, `HealthService` |
| Constants                       | `UPPER_SNAKE_CASE` | `API_V1_PREFIX`             |
| React components and files      | `PascalCase`       | `StatusBadge.tsx`           |
| Hooks                           | `useCamelCase`     | `useBackendHealth.ts`       |
| Other TS files                  | `camelCase`        | `apiClient.ts`              |
| URL paths                       | `kebab-case`, plural nouns | `/api/v1/incidents` |
| Environment variables           | `UPPER_SNAKE_CASE` | `DATABASE_URL`              |
| Branches                        | `<issue-number>/<type>/<short-description>` | `12/feat/backend-foundation` |

## 5. API conventions

- Business endpoints are versioned under **`/api/v1`**.
- Infrastructure probes are **unversioned**:
  - `GET /health`: liveness. The process is running. No dependency checks.
  - `GET /ready`: readiness. Dependencies (database) are reachable. Returns `503` when not ready.
- All errors use one envelope:

  ```json
  {
    "error": {
      "code": "validation_error",
      "message": "A human-readable, safe message.",
      "request_id": "4f1c...",
      "details": [{ "field": "body.title", "message": "String should have at least 3 characters" }]
    }
  }
  ```

- `details` is optional and only present on validation errors (`422`). It is built from the field location and the validation message only. Submitted values are never echoed back.
- Error responses never include stack traces, exception messages, SQL, credentials, hostnames or other internal details. Those are logged server-side with the same `request_id`.
- **Pagination:** list endpoints take `limit` (default 20, max 100) and `offset` query parameters and return `{ "items": [...], "total": n, "limit": l, "offset": o }`. The sort order is always deterministic (it ends with a unique column).
- **Partial updates:** `PATCH` applies only the fields present in the body. Sending `null` for a required field is a validation error.
- **Deleting incidents:** incident history is a data source for later phases, so incidents are normally closed (`resolved`), not removed. `DELETE` exists for mistakes and test data, but protected incidents (the seeded sample history) cannot be deleted and return `409 incident_protected`.

### Persistence conventions

- Enumerated values are Python `StrEnum`s stored as `VARCHAR` with a named `CHECK` constraint, not native PostgreSQL `ENUM` types, which are awkward to alter in migrations.
- Timestamps are `timestamptz`. `created_at` and `updated_at` default to `now()` in the database.
- Primary keys are UUIDs generated by the application.

## 6. Configuration

- All configuration comes from **environment variables** (12-factor), loaded and validated at startup by a typed `Settings` class. Invalid configuration fails fast.
- `.env.example` documents every variable with safe placeholder values. Real `.env` files are never committed.
- Behaviour that differs by environment (CORS origins, OpenAPI docs, log level) is controlled by configuration, not by code branches on environment names.

## 7. Logging

- Structured JSON logs (stdlib `logging`) with a `request_id` on every request.
- Never log secrets, tokens, passwords or full request bodies that may contain personal data.

## 8. Testing

- `backend/tests/unit/`: fast tests with no external dependencies. Use dependency overrides for the database.
- `backend/tests/integration/`: tests against a real PostgreSQL instance (service container in CI). The schema is created with `alembic upgrade head`, not `create_all`. Each test runs inside an outer transaction that is rolled back afterwards (the session uses `join_transaction_mode="create_savepoint"`), so tests leave no rows behind.
- Tests are written alongside each feature, not afterwards.
- The frontend is validated through linting, type checking and a production build in CI.
- A CI `docker` job builds both images, starts the Compose stack and checks `/health`, `/ready` and the frontend, so Dockerfile, entrypoint and startup migration failures are caught before merge.

## 9. Git workflow

- **Planning:** each phase is a GitHub Project. Each stage is a GitHub Issue in that project.
- **Branch model:**

  ```text
  main                      ← released phases only, tagged (v0.1.0, v0.2.0, …)
  └── phase/1-foundation    ← integration branch for one phase
      ├── 3/chore/project-setup
      ├── 4/feat/backend-foundation
      └── …                 ← one branch per issue
  ```

| Branch | Naming | Created from | Merged into | Merge method |
| --- | --- | --- | --- | --- |
| Default | `main` | — | — | — |
| Phase | `phase/<number>-<theme>` (e.g. `phase/1-foundation`) | `main` | `main`, when every issue in the phase is done | Merge commit |
| Stage | `<issue-number>/<type>/<short-description>` (e.g. `12/feat/backend-foundation`) | its phase branch | its phase branch | Squash merge |

- In stage branch names:
  - `<issue-number>`: the GitHub issue number, without `#`.
  - `<type>`: a Conventional Commit type (`feat`, `fix`, `chore`, `docs`, `test`, `ci`, `refactor`).
  - `<short-description>`: lowercase kebab-case, a few words.
- **Squash merge for stages** keeps one clean commit per issue on the phase branch. **Merge commit for phases** keeps those per-issue commits visible in `main`'s history.
- **Closing issues:** GitHub only auto-closes issues when a PR merges into the default branch (`main`). Stages PRs reference their issue with `Refs #<issue-number>`. The phase PR into `main` lists `Closes #<issue-number>` for every issue in the phase.
- **Releases:** after a phase branch merges, `main` is tagged with an annotated semantic version tag (`v0.1.0`) and a GitHub Release is published. The phase branch is then deleted.
- **Protection:** once CI exists, `main` and `phase/*` require passing CI checks and a pull request, so there are no direct pushes.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `chore:`, `docs:`, `test:`, `ci:`, `refactor:`.