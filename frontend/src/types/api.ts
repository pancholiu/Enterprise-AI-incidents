/** Body of every failing backend response (docs/architecture.md, "API conventions"). */
export interface ErrorEnvelope {
  error: {
    code: string
    message: string
    request_id: string | null
  }
}

/** GET /api/v1/info. Mirrors backend/app/schemas/info.py. */
export interface InfoResponse {
  name: string
  version: string
  environment: string
}

/** GET /ready, on 200 and on 503. Mirrors backend/app/schemas/health.py. */
export interface ReadinessResponse {
  status: 'ready' | 'not_ready'
  checks: {
    database: 'ok' | 'unavailable'
  }
}
