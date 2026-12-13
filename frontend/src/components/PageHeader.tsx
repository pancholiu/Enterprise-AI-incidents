import { useEffect, type ReactNode } from 'react'
import styles from './PageHeader.module.css'

const APP_NAME = 'Enterprise AI Incident Assistant'

interface PageHeaderProps {
  title: string
  description?: string
  /** Page-level actions, e.g. a primary link or button. */
  actions?: ReactNode
}

/**
 * Page title block. Renders the page's only <h1> and sets the document title to match, so the
 * browser tab, history entries and screen readers name the page, not just the app.
 */
export function PageHeader({ title, description, actions }: PageHeaderProps) {
  useEffect(() => {
    document.title = `${title} · ${APP_NAME}`
  }, [title])

  return (
    <header className={styles.header}>
      <div className={styles.text}>
        <h1 className={styles.title}>{title}</h1>
        {description && <p className={styles.description}>{description}</p>}
      </div>
      {actions && <div className={styles.actions}>{actions}</div>}
    </header>
  )
}
