import styles from './StatusBadge.module.css'

export type StatusTone = 'success' | 'danger' | 'warning' | 'info' | 'neutral'

interface StatusBadgeProps {
  tone: StatusTone
  label: string
}

/**
 * Coloured label with a dot. Generic on purpose: callers map their own
 * statuses (readiness, incident status, ...) onto a tone.
 * The label carries the meaning, so colour is never the only signal.
 */
export function StatusBadge({ tone, label }: StatusBadgeProps) {
  return (
    <span className={`${styles.badge} ${styles[tone]}`}>
      <span className={styles.dot} aria-hidden="true" />
      {label}
    </span>
  )
}
