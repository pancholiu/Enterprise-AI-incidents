import { useEffect, useId, useRef, type ReactNode } from 'react'
import styles from './Dialog.module.css'

interface DialogProps {
  open: boolean
  /** Called for every dismissal: the close button, Escape, or the parent closing it. */
  onClose: () => void
  title: string
  description?: string
  children: ReactNode
}

function CloseIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

/**
 * A modal dialog on the native `<dialog>` element. `showModal()` gives, for free and correctly:
 * a focus trap, Escape to close, an inert page behind it, the top layer (no z-index fights)
 * and focus returned to the opener on close.
 *
 * Content is mounted only while open, so each opening starts fresh (empty form, no old error).
 * An element marked `data-autofocus` gets focus on open; otherwise the browser picks the first
 * focusable one. Clicking the backdrop does not close it: a misclick must not lose a typed form.
 */
export function Dialog({ open, onClose, title, description, children }: DialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const descriptionId = useId()

  // `open` is React state; the element's own open state is synced to it here.
  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    if (open && !dialog.open) {
      dialog.showModal()
      dialog.querySelector<HTMLElement>('[data-autofocus]')?.focus()
    } else if (!open && dialog.open) {
      dialog.close()
    }
  }, [open])

  return (
    <dialog
      ref={dialogRef}
      className={styles.dialog}
      aria-labelledby={titleId}
      aria-describedby={description ? descriptionId : undefined}
      // Fires however it closed (Escape included), so React state never disagrees with the element.
      onClose={onClose}
    >
      <header className={styles.header}>
        <div className={styles.heading}>
          <h2 id={titleId} className={styles.title}>
            {title}
          </h2>
          {description && (
            <p id={descriptionId} className={styles.description}>
              {description}
            </p>
          )}
        </div>
        <button type="button" className={styles.closeButton} aria-label="Close" onClick={onClose}>
          <CloseIcon />
        </button>
      </header>
      {open && children}
    </dialog>
  )
}
