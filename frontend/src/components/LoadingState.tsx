import styles from './LoadingState.module.css'

interface LoadingStateProps {
  /** What is loading, e.g. "Loading readiness…". Announced to screen readers. */
  label: string
}

export function LoadingState({ label }: LoadingStateProps) {
  return (
    <div className={styles.loading} role="status">
      <span className={styles.spinner} aria-hidden="true" />
      <span>{label}</span>
    </div>
  )
}
