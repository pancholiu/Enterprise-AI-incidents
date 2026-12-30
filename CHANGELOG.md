# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Removed

- The sample incident seed script. Phase 2 replaces it with a new incident dataset.

## [0.1.0] - 2026-12-13

Phase 1, Application Foundation. A working full-stack incident manager that later phases build their AI features on. No AI features are included yet.

### Added

- **Incident management API** under `/api/v1/incidents`: create, list, get, update and delete.
  - Lists are paginated (`limit`/`offset`) and filterable by `status` and `severity`, in a stable order.
  - `PATCH` applies only the fields sent. `resolved_at` is set on resolve and cleared on reopen.
  - Sample incidents from the seed script are protected: deleting one returns `409 incident_protected`.
  - The full contract, including error responses, is documented in OpenAPI at `/docs`.
- **Incident management UI**: incident list with filters and pagination kept in the URL, a detail page with status changes, a shared create/edit form showing API validation errors on the matching field, and delete with confirmation.
- **Overview page** showing backend readiness and application details, plus a sidebar indicator that polls `/health`.
- **Application layout**: responsive sidebar that becomes a drawer on mobile, dark theme built on CSS design tokens, and reusable components (`PageHeader`, `Card`, `StatusBadge`, `LoadingState`, `EmptyState`, `ErrorState`, `Button`, `FormField`, `Dialog`).
- **Accessibility**: full keyboard support, focus management on navigation and in dialogs, and live-region announcements.
- **Backend foundation**: FastAPI app factory, typed settings that fail fast on invalid configuration, JSON logs with a request ID, and one error envelope that never leaks internal details.
- **Probes**: unversioned `GET /health` (liveness) and `GET /ready` (readiness, checks the database and returns `503` when it is unreachable).
- **Database**: PostgreSQL with SQLAlchemy 2.0 and psycopg 3, Alembic migrations, and a seed script with realistic sample incidents.
- **Docker Compose** development stack (database, backend, frontend) with healthchecks, migrations on backend start, non-root containers and hot reload that works on Windows.
- **Continuous integration** on GitHub Actions:
  - Backend: Ruff lint and format check, migrations, and unit plus integration tests against a PostgreSQL service.
  - Frontend: Oxlint, type check and production build.
  - Docker: image build and a smoke test of the full Compose stack.
- **Documentation**: README with setup, run, test and troubleshooting instructions, architecture conventions, ADR 0001 (modular monolith), and backend and frontend guides.

[Unreleased]: https://github.com/pancholiu/Enterprise-AI-incidents/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/pancholiu/Enterprise-AI-incidents/releases/tag/v0.1.0
