import type { ButtonHTMLAttributes } from 'react'
import styles from './Button.module.css'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /**
   * `primary` for the main action on a page, `secondary` for the rest (both match `ButtonLink`).
   * `danger` only for destructive actions, such as confirming a delete.
   */
  variant?: 'primary' | 'secondary' | 'danger'
  /** Shows a spinner and disables the button, e.g. while a mutation is pending. */
  loading?: boolean
}

/** A button for actions. Use `ButtonLink` for navigation. */
export function Button({
  variant = 'primary',
  loading = false,
  disabled,
  type = 'button',
  className,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      {...rest}
      // Default to "button": the HTML default is "submit", which submits any enclosing form.
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={[styles.button, styles[variant], className].filter(Boolean).join(' ')}
    >
      {loading && <span className={styles.spinner} aria-hidden="true" />}
      {children}
    </button>
  )
}
