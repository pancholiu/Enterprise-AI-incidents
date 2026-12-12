import type {
  Incident,
  IncidentCreate,
  IncidentListParams,
  IncidentPage,
  IncidentUpdate,
} from '../types/api.ts'
import { apiRequest } from './client.ts'

const BASE_PATH = '/api/v1/incidents'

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

/** Sends only the keys present in `body` (PATCH semantics). */
export function updateIncident(id: string, body: IncidentUpdate): Promise<Incident> {
  return apiRequest<Incident>(`${BASE_PATH}/${encodeURIComponent(id)}`, { method: 'PATCH', body })
}
