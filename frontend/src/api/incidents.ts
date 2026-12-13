import type {
  Incident,
  IncidentCreate,
  IncidentListParams,
  IncidentPage,
  IncidentUpdate,
} from '../types/api.ts'
import { apiRequest } from './client.ts'
import { ApiError } from './errors.ts'

const BASE_PATH = '/api/v1/incidents'

/**
 * Whether a `getIncident` error means "there is no incident at this address":
 * - 404 `incident_not_found`: a well-formed id that does not exist (or no longer does).
 * - 422: the only input of GET /incidents/{id} is the path id, so a 422 means it is not a UUID.
 * Any other failure (network, 5xx, a 404 without the envelope) is a real error with a retry.
 */
export function isIncidentNotFound(error: Error): boolean {
  if (!(error instanceof ApiError)) return false
  return (error.status === 404 && error.code === 'incident_not_found') || error.status === 422
}

/** Lists incidents, newest first. Unset filters are left out of the query string. */
export function listIncidents(
  params: IncidentListParams = {},
  signal?: AbortSignal,
): Promise<IncidentPage> {
  const query = new URLSearchParams()
  if (params.status) query.set('status', params.status)
  if (params.severity) query.set('severity', params.severity)
  if (params.limit !== undefined) query.set('limit', String(params.limit))
  if (params.offset !== undefined) query.set('offset', String(params.offset))

  const search = query.toString()
  return apiRequest<IncidentPage>(search ? `${BASE_PATH}?${search}` : BASE_PATH, { signal })
}

export function getIncident(id: string, signal?: AbortSignal): Promise<Incident> {
  return apiRequest<Incident>(`${BASE_PATH}/${encodeURIComponent(id)}`, { signal })
}

export function createIncident(body: IncidentCreate): Promise<Incident> {
  return apiRequest<Incident>(BASE_PATH, { method: 'POST', body })
}

/** Permanent. A protected incident is refused with 409 `incident_protected`. */
export function deleteIncident(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

/** Sends only the keys present in `body` (PATCH semantics). */
export function updateIncident(id: string, body: IncidentUpdate): Promise<Incident> {
  return apiRequest<Incident>(`${BASE_PATH}/${encodeURIComponent(id)}`, { method: 'PATCH', body })
}
