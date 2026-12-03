# Backend

FastAPI service for the Enterprise AI Incident Assistant.

## Prerequisites

- Python 3.12 or newer (CI uses 3.12)

## Setup

Run these from the `backend/` directory (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
```

On macOS or Linux, activate with `source .venv/bin/activate` and copy with `cp`.

## Configuration

Settings are read from environment variables and from `.env` in the current directory. Environment variables take precedence. Invalid values stop the application at startup.

| Variable       | Default                            | Description                                          |
| -------------- | ---------------------------------- | ---------------------------------------------------- |
| `APP_NAME`     | `Enterprise AI Incident Assistant` | Display name returned by `/api/v1/info`              |
| `APP_ENV`      | `development`                      | `development`, `test` or `production`                |
| `APP_VERSION`  | Version in `pyproject.toml`        | Optional override                                    |
| `LOG_LEVEL`    | `INFO`                             | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`    |
| `CORS_ORIGINS` | `http://localhost:5173`            | Comma-separated origins; no paths or wildcards       |
| `DOCS_ENABLED` | `false`                            | Serves `/docs`, `/redoc` and `/openapi.json` if true |

To browse the API docs locally, set `DOCS_ENABLED=true` in `.env`.

## Run

```powershell
uvicorn app.main:app --reload
```

The API listens on `http://localhost:8000`.

| Endpoint           | Purpose                                  |
| ------------------ | ---------------------------------------- |
| `GET /health`      | Liveness check; no dependency checks     |
| `GET /api/v1/info` | Application name, version and environment |

## Test and lint

```powershell
pytest
pytest --cov=app
ruff check .
ruff format --check .
ruff format .          # apply formatting
```

CI runs `ruff check .`, `ruff format --check .` and `pytest`.

## Errors and request IDs

Errors share one envelope:

```json
{ "error": { "code": "not_found", "message": "The requested resource was not found.", "request_id": "..." } }
```

Responses carry an `X-Request-ID` header, which also appears in the JSON logs. A safe incoming `X-Request-ID` is reused.
