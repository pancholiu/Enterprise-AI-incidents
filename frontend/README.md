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
| `/incidents/:id`      | Incident detail |
| `/incidents/:id/edit` | Edit incident   |

New incidents are created in a dialog opened by the "New incident" button (Overview and Incidents pages), not on a page of their own.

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

## Styling conventions

Styling uses plain CSS: design tokens (CSS custom properties) plus CSS Modules. There is no UI or CSS framework.

### Tokens

- Tokens live in [src/styles/tokens.css](src/styles/tokens.css), on `:root`. Global styles (reset, font stack, focus outline, reduced motion) live in [src/styles/global.css](src/styles/global.css). [src/main.tsx](src/main.tsx) imports both once.
- Colours are named by role, not by hue: `--color-bg`, `--color-surface`, `--color-primary`, `--color-accent`, `--color-text`, plus supporting tokens such as `--color-text-muted`, `--color-border`, `--color-danger` and `--color-warning`.
- Spacing, radii, font sizes and weights, z-index layers, durations and `--sidebar-width` are tokens too.
- Dark mode is the only theme (`color-scheme: dark`). A light theme would be a second token set, with no component changes.

Rules:

- A component never hard-codes a colour, spacing, radius or font size. Use a token, or add one to `tokens.css` if none fits. Hairline border widths (`1px`) are the accepted exception.
- Derive tints from tokens with `color-mix()` instead of adding a new literal colour.
- Custom properties cannot be used inside `@media`. The single layout breakpoint is `48rem` (768 px) in [AppLayout.module.css](src/layouts/AppLayout.module.css).

### CSS Modules

- Each component has its styles next to it: `Name.tsx` and `Name.module.css`. Class names are scoped to the file, so there are no global class names to collide.
- Import the module as `styles` and use `styles.className`. Variants map a prop onto a class, for example `styles[tone]` in `StatusBadge`.
- Pages compose shared components and normally have no stylesheet of their own. Add a `Page.module.css` only for page-level layout, such as the card grid in `OverviewPage`.

### Components

Reusable components live in [src/components/](src/components/). They are presentational: typed props, no data fetching. Pages and hooks fetch data and pass it down.

| Component       | Purpose                                                              |
| --------------- | -------------------------------------------------------------------- |
| `PageHeader`    | The page's only `<h1>`, an optional description and actions          |
| `Card`          | Surface container with an optional title and actions                 |
| `StatusBadge`   | Tone (`success`, `danger`, `warning`, `info`, `neutral`) plus a label |
| `LoadingState`  | Spinner and text, announced with `role="status"`                     |
| `EmptyState`    | Dashed placeholder with a title, description and optional action     |
| `ErrorState`    | Safe error message, request ID and optional retry, with `role="alert"` |
| `ButtonLink`    | A router link styled as a button                                     |
| `BackendStatus` | The sidebar health indicator                                         |

`ErrorState` shows only the safe message from `ApiError` and the request ID, never raw error details.

The application shell (sidebar, mobile drawer, skip link) is in [src/layouts/AppLayout.tsx](src/layouts/AppLayout.tsx).

## Structure

See [docs/architecture.md](../docs/architecture.md#3-frontend-structure).
