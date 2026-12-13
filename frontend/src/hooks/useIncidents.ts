import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../api/errors.ts'
import {
  createIncident,
  deleteIncident,
  getIncident,
  listIncidents,
  updateIncident,
} from '../api/incidents.ts'
import type { IncidentCreate, IncidentListParams, IncidentUpdate } from '../types/api.ts'

/**
 * Query keys for incidents, from broad to narrow, so one prefix can invalidate a whole group:
 * `incidentKeys.lists()` matches every list, whatever its filters.
 */
export const incidentKeys = {
  all: ['incidents'] as const,
  lists: () => [...incidentKeys.all, 'list'] as const,
  list: (params: IncidentListParams) => [...incidentKeys.lists(), params] as const,
  details: () => [...incidentKeys.all, 'detail'] as const,
  detail: (id: string) => [...incidentKeys.details(), id] as const,
}

/**
 * A 4xx will not change on retry (404 not found, 422 malformed id), so fail fast and let the page
 * show it. Network errors, timeouts and 5xx keep TanStack Query's default of three retries.
 */
function retryUnlessClientError(failureCount: number, error: Error): boolean {
  const status = error instanceof ApiError ? error.status : undefined
  if (status !== undefined && status >= 400 && status < 500) return false
  return failureCount < 3
}

/**
 * One page of incidents. While the next page or filter loads, the previous page stays on screen
 * (`isPlaceholderData` is true), so the table does not flash a loading state.
 */
export function useIncidents(params: IncidentListParams) {
  return useQuery({
    queryKey: incidentKeys.list(params),
    queryFn: ({ signal }) => listIncidents(params, signal),
    placeholderData: keepPreviousData,
    retry: retryUnlessClientError,
    // The backend may be on localhost, so fetch even when the browser reports no network.
    networkMode: 'always',
  })
}

export function useIncident(id: string) {
  return useQuery({
    queryKey: incidentKeys.detail(id),
    queryFn: ({ signal }) => getIncident(id, signal),
    retry: retryUnlessClientError,
    networkMode: 'always',
  })
}

/** A new incident can land on any list page or filter, so every list is invalidated. */
export function useCreateIncident() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: IncidentCreate) => createIncident(body),
    onSuccess: (incident) => {
      // Seed the detail cache: the app opens the detail page right after creating.
      queryClient.setQueryData(incidentKeys.detail(incident.id), incident)
      return queryClient.invalidateQueries({ queryKey: incidentKeys.lists() })
    },
    networkMode: 'always',
  })
}

/**
 * The PATCH response is the full updated incident, so it replaces the detail cache directly
 * (no refetch). Lists are invalidated because the change can move the incident between filters.
 */
export function useUpdateIncident(id: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: IncidentUpdate) => updateIncident(id, body),
    onSuccess: (incident) => {
      queryClient.setQueryData(incidentKeys.detail(id), incident)
      return queryClient.invalidateQueries({ queryKey: incidentKeys.lists() })
    },
    networkMode: 'always',
  })
}

/**
 * The detail entry is removed, not invalidated: invalidating would refetch a 404, and keeping it
 * would let Back show the deleted incident from cache. Every list may contain it, so all are
 * invalidated. The caller navigates away in its own `onSuccess`.
 */
export function useDeleteIncident(id: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => deleteIncident(id),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: incidentKeys.detail(id), exact: true })
      return queryClient.invalidateQueries({ queryKey: incidentKeys.lists() })
    },
    networkMode: 'always',
  })
}
