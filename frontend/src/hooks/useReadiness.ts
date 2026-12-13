import { useQuery } from '@tanstack/react-query'
import { getReadiness } from '../api/readiness.ts'

/**
 * A backend that is not ready is data (`status: 'not_ready'`), not a query error.
 * Only network, timeout and unexpected failures put the query in the error state.
 */
export function useReadiness() {
  return useQuery({
    queryKey: ['readiness'],
    queryFn: ({ signal }) => getReadiness(signal),
    // The backend may be on localhost, so fetch even when the browser reports no network.
    networkMode: 'always',
  })
}
