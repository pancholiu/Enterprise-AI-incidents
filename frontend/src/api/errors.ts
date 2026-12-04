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
  cause?: unknown
}

/** The only error a failed request throws. */
export class ApiError extends Error {
  readonly kind: ApiErrorKind
  readonly status?: number
  /** Stable backend error code, present when the body was an error envelope. */
  readonly code?: string
  readonly requestId?: string

  constructor(kind: ApiErrorKind, message: string, options: ApiErrorOptions = {}) {
    super(message, { cause: options.cause })
    this.name = 'ApiError'
    this.kind = kind
    this.status = options.status
    this.code = options.code
    this.requestId = options.requestId
  }
}
