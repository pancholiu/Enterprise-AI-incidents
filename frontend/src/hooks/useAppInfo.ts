import { useQuery } from '@tanstack/react-query'
import { getAppInfo } from '../api/info.ts'

export function useAppInfo() {
  return useQuery({
    queryKey: ['app-info'],
    queryFn: ({ signal }) => getAppInfo(signal),
    // The backend may be on localhost, so fetch even when the browser reports no network.
    networkMode: 'always',
  })
}
