import type { FieldError } from '../types/api.ts'

/**
 * - network: no response (server down, DNS failure, blocked by CORS)
 * - timeout: no complete response in time
 * - http: the server answered with an error status
 * - invalid_response: success status, but the body is not JSON
 */
export type ApiErrorKind = 'network' | 'timeout' | 'http' | 'invalid_response'

interface ApiErrorOptions {
  status?: number
  code?: string
  requestId?: string
  details?: FieldError[]
  cause?: unknown
}

/** The only error a failed request throws. */
export class ApiError extends Error {
  readonly kind: ApiErrorKind
  readonly status?: number
  /** Stable backend error code, present when the body was an error envelope. */
  readonly code?: string
  readonly requestId?: string
  /** Invalid inputs of a validation error (422), present when the envelope carried them. */
  readonly details?: FieldError[]

  constructor(kind: ApiErrorKind, message: string, options: ApiErrorOptions = {}) {
    super(message, { cause: options.cause })
    this.name = 'ApiError'
    this.kind = kind
    this.status = options.status
    this.code = options.code
    this.requestId = options.requestId
    this.details = options.details
  }
}

/**
 * What an error state may show. Only ApiError carries a safe, user-facing message;
 * anything else (a bug, a thrown string) gets generic text, so internals never reach the screen.
 */
export function errorStateProps(error: unknown): { message: string; requestId?: string } {
  if (error instanceof ApiError) {
    return { message: error.message, requestId: error.requestId }
  }
  return { message: 'Something went wrong. Please try again.' }
}

// Where FastAPI says the input was sent. Stripped so keys match form field names.
const LOCATION_PREFIX = /^(body|query|path|header|cookie)\./

/**
 * Maps field names to their first message: `{ title: 'String should have at least 3 characters' }`.
 * Empty for errors without details, so callers can use it on any error.
 */
export function fieldErrors(error: unknown): Record<string, string> {
  const result: Record<string, string> = {}
  if (!(error instanceof ApiError) || !error.details) return result

  for (const { field, message } of error.details) {
    const name = field.replace(LOCATION_PREFIX, '')
    // Pydantic can report several problems for one field; the first is enough for a form.
    result[name] ??= message
  }
  return result
}
