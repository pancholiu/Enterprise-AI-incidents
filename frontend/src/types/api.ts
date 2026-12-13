/**
 * One invalid input of a 422. Mirrors backend/app/schemas/errors.py.
 * `field` is the dotted location, starting with where the input was sent: `body.title`, `query.status`.
 */
export interface FieldError {
  field: string
  message: string
}

/** Body of every failing backend response (docs/architecture.md, "API conventions"). */
export interface ErrorEnvelope {
  error: {
    code: string
    message: string
    request_id: string | null
    /** Only on validation errors (422). */
    details?: FieldError[]
  }
}

/** GET /api/v1/info. Mirrors backend/app/schemas/info.py. */
export interface InfoResponse {
  name: string
  version: string
  environment: string
}

// Incidents. Mirrors backend/app/models/incident.py and backend/app/schemas/incidents.py.

/** Allowed values, in display order. The types below derive from them, so there is one source. */
export const INCIDENT_SEVERITIES = ['low', 'medium', 'high'] as const
export const INCIDENT_STATUSES = ['open', 'investigating', 'resolved'] as const

export type IncidentSeverity = (typeof INCIDENT_SEVERITIES)[number]
export type IncidentStatus = (typeof INCIDENT_STATUSES)[number]

/** IncidentRead. Datetimes are ISO 8601 strings; `id` is a UUID. */
export interface Incident {
  id: string
  title: string
  description: string
  severity: IncidentSeverity
  status: IncidentStatus
  affected_service: string
  created_at: string
  updated_at: string
  resolved_at: string | null
  /** Sample data: can be edited but never deleted (DELETE returns 409 `incident_protected`). */
  is_protected: boolean
}

/** GET /api/v1/incidents. */
export interface IncidentPage {
  items: Incident[]
  total: number
  limit: number
  offset: number
}

/** POST /api/v1/incidents. New incidents always start as `open`. */
export interface IncidentCreate {
  title: string
  description: string
  severity: IncidentSeverity
  affected_service: string
}

/**
 * PATCH /api/v1/incidents/{id}. Only the keys present are applied (`exclude_unset`).
 * Omit a key to leave it unchanged: an explicit `null` is a 422.
 */
export interface IncidentUpdate {
  title?: string
  description?: string
  severity?: IncidentSeverity
  status?: IncidentStatus
  affected_service?: string
}

/** Query params of GET /api/v1/incidents. Omitted values use the backend defaults (limit 20, offset 0). */
export interface IncidentListParams {
  status?: IncidentStatus
  severity?: IncidentSeverity
  /** 1–100. */
  limit?: number
  /** ≥ 0. */
  offset?: number
}

/** GET /ready, on 200 and on 503. Mirrors backend/app/schemas/health.py. */
export interface ReadinessResponse {
  status: 'ready' | 'not_ready'
  checks: {
    database: 'ok' | 'unavailable'
  }
}
