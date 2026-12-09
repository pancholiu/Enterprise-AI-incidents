import type { InfoResponse } from '../types/api.ts'
import { apiRequest } from './client.ts'

export function getAppInfo(signal?: AbortSignal): Promise<InfoResponse> {
  return apiRequest<InfoResponse>('/api/v1/info', { signal })
}
