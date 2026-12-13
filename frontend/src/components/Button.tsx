import type { ButtonHTMLAttributes, MouseEvent } from 'react'
import styles from './Button.module.css'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /**
   * `primary` for the main action on a page, `secondary` for the rest (both match `ButtonLink`).
   * `danger` only for destructive actions, such as confirming a delete.
   */
  variant?: 'primary' | 'secondary' | 'danger'
  /** Shows a spinner and makes the button inactive, e.g. while a mutation is pending. */
  loading?: boolean
}

/**
 * A button for actions. Use `ButtonLink` for navigation.
 *
 * Two ways to switch it off:
 * - `disabled`: the native attribute. The button leaves the tab order. Use it when the action
 *   is not available at all (for example, deleting a protected incident).
 * - `loading` or `aria-disabled`: the button looks and is announced as unavailable, ignores
 *   clicks (and form submission), but keeps focus. Use it for a button that is switched off
 *   right after the user activates it, such as Save or Next: a natively disabled button drops
 *   keyboard focus to <body>, and the user loses their place.
 */
export function Button({
  variant = 'primary',
  loading = false,
  disabled,
  type = 'button',
  className,
  children,
  onClick,
  ...rest
}: ButtonProps) {
  const ariaDisabled = rest['aria-disabled']
  const inactive = loading || ariaDisabled === true || ariaDisabled === 'true'

  const handleClick = (event: MouseEvent<HTMLButtonElement>) => {
    if (inactive) {
      // Also cancels the form submission a submit button's click would start.
      event.preventDefault()
      return
    }
    onClick?.(event)
  }

  return (
    <button
      {...rest}
      // Default to "button": the HTML default is "submit", which submits any enclosing form.
      type={type}
      disabled={disabled}
      aria-disabled={inactive || undefined}
      aria-busy={loading || undefined}
      onClick={handleClick}
      className={[styles.button, styles[variant], className].filter(Boolean).join(' ')}
    >
      {loading && <span className={styles.spinner} aria-hidden="true" />}
      {children}
    </button>
  )
}
