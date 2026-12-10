import type { ReactNode } from 'react'
import { Link } from 'react-router'
import styles from './ButtonLink.module.css'

interface ButtonLinkProps {
  to: string
  /** `primary` for the main action on a page, `secondary` for the rest. */
  variant?: 'primary' | 'secondary'
  children: ReactNode
}

/** A router link styled as a button. Use it for navigation, never for actions. */
export function ButtonLink({ to, variant = 'primary', children }: ButtonLinkProps) {
  return (
    <Link to={to} className={`${styles.button} ${styles[variant]}`}>
      {children}
    </Link>
  )
}
