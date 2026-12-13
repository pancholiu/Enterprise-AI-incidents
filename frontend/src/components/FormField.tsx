import type {
  InputHTMLAttributes,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from 'react'
import type { SelectOption } from '../lib/incidentPresentation.ts'
import styles from './FormField.module.css'

/** FormField sets these on the control itself, so callers cannot pass them. */
type ManagedAttributes = 'id' | 'className' | 'aria-invalid' | 'aria-describedby'

interface FieldBase {
  /** Links the label to the control, and prefixes the hint and error ids. */
  id: string
  label: string
  /** Help text that is always shown, e.g. "3–200 characters". */
  hint?: string
  /** When set, the control is marked invalid and the message is read with it. */
  error?: string
}

type TextFieldProps = FieldBase & {
  kind: 'text'
} & Omit<InputHTMLAttributes<HTMLInputElement>, ManagedAttributes | 'type'>

type TextareaFieldProps = FieldBase & {
  kind: 'textarea'
} & Omit<TextareaHTMLAttributes<HTMLTextAreaElement>, ManagedAttributes>

type SelectFieldProps = FieldBase & {
  kind: 'select'
  options: readonly SelectOption[]
  /** Adds a first option with an empty value, e.g. "All statuses" or "Choose a severity". */
  placeholder?: string
} & Omit<SelectHTMLAttributes<HTMLSelectElement>, ManagedAttributes>

export type FormFieldProps = TextFieldProps | TextareaFieldProps | SelectFieldProps

/**
 * A label, a control and its messages, wired for assistive technology:
 * the label uses `htmlFor`, and the hint and error are joined into `aria-describedby`.
 * Validation is the caller's job: pass `error` and FormField shows it.
 */
export function FormField(props: FormFieldProps) {
  // Object rest on a union keeps it a union, so `control.kind` still narrows below.
  const { id, label, hint, error, ...control } = props
  const hintId = hint ? `${id}-hint` : undefined
  const errorId = error ? `${id}-error` : undefined

  const managed: ManagedProps = {
    id,
    className: styles.control,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': [hintId, errorId].filter(Boolean).join(' ') || undefined,
  }

  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
        {/* `required` on the control already tells screen readers; the asterisk is visual only. */}
        {control.required && (
          <span className={styles.required} aria-hidden="true">
            {' '}
            *
          </span>
        )}
      </label>
      {hint && (
        <p id={hintId} className={styles.hint}>
          {hint}
        </p>
      )}
      {renderControl(control, managed)}
      {error && (
        <p id={errorId} className={styles.error}>
          {error}
        </p>
      )}
    </div>
  )
}

/** `Omit` on a union merges its members; this applies it to each member, so `kind` still narrows. */
type DistributiveOmit<T, K extends PropertyKey> = T extends unknown ? Omit<T, K> : never

type ControlProps = DistributiveOmit<FormFieldProps, keyof FieldBase>

interface ManagedProps {
  id: string
  className: string
  'aria-invalid': true | undefined
  'aria-describedby': string | undefined
}

/** Strips FormField's own props (`kind`, `options`, `placeholder`) so they never reach the DOM. */
function renderControl(control: ControlProps, managed: ManagedProps) {
  switch (control.kind) {
    case 'text': {
      const { kind: _kind, ...rest } = control
      return <input {...rest} {...managed} type="text" />
    }
    case 'textarea': {
      const { kind: _kind, ...rest } = control
      return <textarea {...rest} {...managed} />
    }
    case 'select': {
      const { kind: _kind, options, placeholder, ...rest } = control
      return (
        <select {...rest} {...managed}>
          {placeholder !== undefined && <option value="">{placeholder}</option>}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      )
    }
  }
}
