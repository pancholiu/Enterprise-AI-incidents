# Frontend

React + TypeScript + Vite application for the Enterprise AI Incident Assistant.

## Prerequisites

- Node.js 24 (the version CI uses)
- The backend running locally, for the health indicator to show `online` (see [backend/README.md](../backend/README.md))

## Setup

Run these from the `frontend/` directory (PowerShell):

```powershell
npm ci
copy .env.example .env
```

On macOS or Linux, copy with `cp`.

## Configuration

Vite reads `.env` when it starts, so restart the dev server after a change.

| Variable            | Required | Description                                                  |
| ------------------- | -------- | ------------------------------------------------------------ |
| `VITE_API_BASE_URL` | Yes      | Base URL of the backend, without a path. Example value: `http://localhost:8000` |

The application fails at startup if the variable is missing. The value is embedded at build time.

Every `VITE_` variable is visible in the browser. Never put secrets in one.

## Run

```powershell
npm run dev
```

The application is served on `http://localhost:5173`. The port is fixed because the backend's `CORS_ORIGINS` allows that origin; if it is taken, Vite fails instead of picking another one.

| Path                  | Page            |
| --------------------- | --------------- |
| `/`                   | Overview        |
| `/incidents`          | Incident list   |
| `/incidents/new`      | Create incident |
| `/incidents/:id`      | Incident detail |
| `/incidents/:id/edit` | Edit incident   |

The pages are placeholders for now. Any other path shows a "not found" page.

## Checks

```powershell
npm run lint         # Oxlint
npm run typecheck    # tsc -b
npm run build        # type check and production build into dist/
npm run preview      # serve the production build locally
```

CI runs `lint`, `typecheck` and `build`. There are no frontend tests yet.

`npm run preview` serves on port 4173, so add `http://localhost:4173` to the backend's `CORS_ORIGINS` to reach the backend from it.

Use `npm run typecheck` rather than `tsc --noEmit`: the root `tsconfig.json` only holds project references, so `tsc --noEmit` checks no files.

## Backend health indicator

The layout polls `GET /health` every 10 seconds.

| State      | Meaning                                                   |
| ---------- | --------------------------------------------------------- |
| `checking` | No result yet                                             |
| `online`   | `200` response with `{"status":"ok"}`                     |
| `degraded` | The server answers with an error status or unexpected body |
| `offline`  | Network error or timeout                                  |

A CORS misconfiguration also shows as `offline`.

## Structure

See [docs/architecture.md](../docs/architecture.md#3-frontend-structure).
