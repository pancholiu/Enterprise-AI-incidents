import styles from './ErrorState.module.css'

interface ErrorStateProps {
  title: string
  /** Safe, user-facing text: pass ApiError.message, never a stack or raw body. */
  message: string
  /** Shown so the user can quote it when reporting the problem. */
  requestId?: string
  onRetry?: () => void
}

export function ErrorState({ title, message, requestId, onRetry }: ErrorStateProps) {
  return (
    <div className={styles.error} role="alert">
      <p className={styles.title}>{title}</p>
      <p className={styles.message}>{message}</p>
      {requestId && (
        <p className={styles.requestId}>
          Request ID: <code>{requestId}</code>
        </p>
      )}
      {onRetry && (
        <button type="button" className={styles.retry} onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  )
}
