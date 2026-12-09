import { type BackendHealth, useBackendHealth } from '../hooks/useBackendHealth.ts'
import type { StatusTone } from './StatusBadge.tsx'
import styles from './BackendStatus.module.css'

const PRESENTATION: Record<BackendHealth, { tone: StatusTone; label: string }> = {
  checking: { tone: 'neutral', label: 'Checking backend…' },
  online: { tone: 'success', label: 'Backend online' },
  degraded: { tone: 'warning', label: 'Backend degraded' },
  offline: { tone: 'danger', label: 'Backend offline' },
}

export function BackendStatus() {
  const { tone, label } = PRESENTATION[useBackendHealth()]

  // role="status" is a polite live region: a change of state is announced, a poll that
  // returns the same state is not, because the text does not change.
  return (
    <p role="status" className={`${styles.status} ${styles[tone]}`}>
      <span className={styles.dot} aria-hidden="true" />
      {label}
    </p>
  )
}
