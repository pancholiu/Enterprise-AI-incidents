import { useId, type ReactNode } from 'react'
import styles from './Card.module.css'

interface CardProps {
  title?: string
  /** Controls shown on the right of the card header, e.g. a button or link. */
  actions?: ReactNode
  children: ReactNode
}

/** Surface container. With a title it becomes a labelled region. */
export function Card({ title, actions, children }: CardProps) {
  const titleId = useId()
  const hasHeader = title !== undefined || actions !== undefined

  return (
    <section className={styles.card} aria-labelledby={title ? titleId : undefined}>
      {hasHeader && (
        <header className={styles.header}>
          {title && (
            <h2 id={titleId} className={styles.title}>
              {title}
            </h2>
          )}
          {actions && <div className={styles.actions}>{actions}</div>}
        </header>
      )}
      <div className={styles.body}>{children}</div>
    </section>
  )
}
