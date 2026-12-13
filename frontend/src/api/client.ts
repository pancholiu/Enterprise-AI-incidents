import type { ErrorEnvelope, FieldError } from '../types/api.ts'
import { API_BASE_URL } from './config.ts'
import { ApiError } from './errors.ts'

const DEFAULT_TIMEOUT_MS = 10_000

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  /** Sent as JSON. */
  body?: unknown
  /** Cancels the request. Cancellation is not a failure, so it is not turned into an ApiError. */
  signal?: AbortSignal
  timeoutMs?: number
}

/**
 * Calls the backend and returns the parsed JSON body (undefined for 204).
 *
 * `T` is an assumption about the body, not a runtime check.
 */
export async function apiRequest<T = unknown>(
  path: `/${string}`,
  { method = 'GET', body, signal, timeoutMs = DEFAULT_TIMEOUT_MS }: RequestOptions = {},
): Promise<T> {
  const timeout = AbortSignal.timeout(timeoutMs)
  let response: Response
  let text: string

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      // Content-Type only with a body: on a GET it would force a needless CORS preflight.
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      // signal is works to cancel the request
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    })
    // Inside the try block: the connection can still drop or time out while the body arrives.
    text = await response.text()
  } catch (cause) {
    if (signal?.aborted) throw cause
    if (timeout.aborted) {
      throw new ApiError('timeout', 'The server took too long to respond.', { cause })
    }
    throw new ApiError('network', 'The server could not be reached.', { cause })
  }

  if (!response.ok) throw toHttpError(response, text)
  if (response.status === 204) return undefined as T

  try {
    return JSON.parse(text) as T
  } catch (cause) {
    throw new ApiError('invalid_response', 'The server sent an unreadable response.', {
      status: response.status,
      requestId: response.headers.get('X-Request-ID') ?? undefined,
      cause,
    })
  }
}

// A proxy or a crashed server may answer without the envelope, so it is checked, not assumed.
function toHttpError(response: Response, text: string): ApiError {
  const envelope = parseEnvelope(text)
  return new ApiError('http', envelope?.error.message ?? 'The request failed.', {
    status: response.status,
    code: envelope?.error.code,
    requestId: envelope?.error.request_id ?? response.headers.get('X-Request-ID') ?? undefined,
    details: envelope?.error.details,
  })
}

function parseEnvelope(text: string): ErrorEnvelope | undefined {
  try {
    const data = JSON.parse(text) as Partial<ErrorEnvelope> | null
    const error = data?.error
    if (typeof error?.code === 'string' && typeof error.message === 'string') {
      // A malformed `details` is dropped, not fatal: the code and message are still useful.
      const details = isFieldErrorList(error.details) ? error.details : undefined
      return { error: { ...error, details } }
    }
  } catch {
    // Not JSON.
  }
  return undefined
}

function isFieldErrorList(value: unknown): value is FieldError[] {
  return (
    Array.isArray(value) &&
    value.every(
      (item: Partial<FieldError> | null) =>
        typeof item?.field === 'string' && typeof item.message === 'string',
    )
  )
}
