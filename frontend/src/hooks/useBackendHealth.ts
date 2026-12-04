import { useQuery } from '@tanstack/react-query'
import { apiRequest } from '../api/client.ts'
import { ApiError } from '../api/errors.ts'

const POLL_INTERVAL_MS = 10_000
// Shorter than the poll interval, so a hung backend is reported before the next check is due.
const TIMEOUT_MS = 5_000

export type BackendHealth = 'checking' | 'online' | 'degraded' | 'offline'

async function checkHealth(signal: AbortSignal): Promise<Exclude<BackendHealth, 'checking'>> {
  try {
    const body = await apiRequest<{ status?: unknown } | null | undefined>('/health', {
      signal,
      timeoutMs: TIMEOUT_MS,
    })
    return body?.status === 'ok' ? 'online' : 'degraded'
  } catch (error) {
    // Anything else is a cancellation or a bug, not a statement about the backend.
    if (!(error instanceof ApiError)) throw error
    return error.kind === 'network' || error.kind === 'timeout' ? 'offline' : 'degraded'
  }
}

export function useBackendHealth(): BackendHealth {
  // An unhealthy backend is a result, not a query error. With errors, a query that has never
  // succeeded goes back to "pending" on every poll and the indicator would flicker.
  const { data } = useQuery({
    queryKey: ['backend-health'],
    queryFn: ({ signal }) => checkHealth(signal),
    refetchInterval: POLL_INTERVAL_MS,
    // The backend may be on localhost, so check even when the browser reports no network.
    networkMode: 'always',
  })
  return data ?? 'checking'
}
