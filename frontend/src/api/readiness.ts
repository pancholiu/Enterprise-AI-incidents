import type { ReadinessResponse } from '../types/api.ts'
import { apiRequest } from './client.ts'
import { ApiError } from './errors.ts'

/**
 * Returns the readiness report, including when the backend is not ready.
 *
 * `/ready` answers 503 with a normal probe body (not the error envelope) when a dependency is down.
 * `apiRequest` throws on any non-2xx status and drops that body, so the 503 is turned back into a
 * result here. The database is the only check, so a 503 means it is unavailable.
 */
export async function getReadiness(signal?: AbortSignal): Promise<ReadinessResponse> {
  try {
    return await apiRequest<ReadinessResponse>('/ready', { signal })
  } catch (error) {
    if (error instanceof ApiError && error.kind === 'http' && error.status === 503) {
      return { status: 'not_ready', checks: { database: 'unavailable' } }
    }
    throw error
  }
}
