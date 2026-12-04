import { useBackendHealth } from '../hooks/useBackendHealth.ts'

export function BackendStatus() {
  const health = useBackendHealth()

  return <p role="status">Backend: {health}</p>
}
