import { useEffect, useRef, useState, type FormEvent } from 'react'
import { errorStateProps, fieldErrors } from '../api/errors.ts'
import {
  INCIDENT_FORM_FIELDS,
  TEXT_LIMITS,
  hasErrors,
  validateIncidentForm,
  type IncidentFormField,
  type IncidentFormValues,
} from '../lib/incidentForm.ts'
import { SEVERITY_OPTIONS } from '../lib/incidentPresentation.ts'
import { Button } from './Button.tsx'
import { ButtonLink } from './ButtonLink.tsx'
import { FormField } from './FormField.tsx'
import styles from './IncidentForm.module.css'

interface IncidentFormProps {
  /** Read once, on mount, like `defaultValue`: later changes do not reset what the user typed. */
  initialValues: IncidentFormValues
  submitLabel: string
  /**
   * What Cancel does: a path makes it a link (the edit page goes back to the incident),
   * a function makes it a button (the create dialog closes).
   */
  cancel: string | (() => void)
  /** Marks the first field for `Dialog` to focus when it opens. */
  autoFocus?: boolean
  /** True while the save request runs: the fields are locked and the button shows a spinner. */
  pending: boolean
  /** The error of the last save, or null. 422 `details` are shown on their fields. */
  error: Error | null
  /** Called only with values that passed client-side validation. */
  onSubmit: (values: IncidentFormValues) => void
}

/** One id per control, so labels, focus and server errors all agree on it. */
const fieldId = (field: IncidentFormField) => `incident-${field.replace('_', '-')}`

const NO_FIELDS: Partial<Record<IncidentFormField, true>> = {}

/**
 * The create and edit form (T7 stage 7). It owns the values and when errors show;
 * the page owns what a submit does (POST or PATCH) and where to go after it.
 *
 * Client errors show once a field has been left (blur) or the form submitted, so the user is not
 * told off while still typing. A server error on a field shows until the user edits that field.
 */
export function IncidentForm({
  initialValues,
  submitLabel,
  cancel,
  autoFocus = false,
  pending,
  error,
  onSubmit,
}: IncidentFormProps) {
  const [values, setValues] = useState(initialValues)
  const [touched, setTouched] = useState(NO_FIELDS)
  const [submitted, setSubmitted] = useState(false)
  // Fields changed since the last submit: their server error is about an old value, so it hides.
  const [editedSinceSubmit, setEditedSinceSubmit] = useState(NO_FIELDS)
  const bannerRef = useRef<HTMLDivElement>(null)

  const clientErrors = validateIncidentForm(values)
  const serverErrors = fieldErrors(error)
  const serverFields = INCIDENT_FORM_FIELDS.filter((field) => serverErrors[field])

  const errorFor = (field: IncidentFormField): string | undefined => {
    if (clientErrors[field] && (touched[field] || submitted)) return clientErrors[field]
    if (!editedSinceSubmit[field]) return serverErrors[field]
    return undefined
  }

  // A failure with nothing to show on a field (network, 5xx, 404, a 422 on the body itself)
  // goes to the banner, so no error is ever silently dropped.
  const banner = error && serverFields.length === 0 ? errorStateProps(error) : undefined

  // When a save fails, move focus to where the problem is: the first field the server
  // rejected, or the banner. Focus also scrolls it into view on a long form.
  useEffect(() => {
    if (!error) return
    const first = INCIDENT_FORM_FIELDS.find((field) => fieldErrors(error)[field])
    if (first) document.getElementById(fieldId(first))?.focus()
    else bannerRef.current?.focus()
  }, [error])

  const change = (field: IncidentFormField, value: string) => {
    setValues((current) => ({ ...current, [field]: value }))
    setEditedSinceSubmit((current) => ({ ...current, [field]: true }))
  }

  const blur = (field: IncidentFormField) => {
    setTouched((current) => ({ ...current, [field]: true }))
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (pending) return
    setSubmitted(true)
    if (hasErrors(clientErrors)) {
      const first = INCIDENT_FORM_FIELDS.find((field) => clientErrors[field])
      if (first) document.getElementById(fieldId(first))?.focus()
      return
    }
    setEditedSinceSubmit(NO_FIELDS)
    onSubmit(values)
  }

  return (
    // noValidate: the browser's own bubbles would show different messages from ours.
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      {banner && (
        <div ref={bannerRef} className={styles.banner} role="alert" tabIndex={-1}>
          <p className={styles.bannerTitle}>The incident could not be saved</p>
          <p>{banner.message}</p>
          {banner.requestId && (
            <p className={styles.requestId}>
              Request ID: <code>{banner.requestId}</code>
            </p>
          )}
        </div>
      )}

      {/* A disabled fieldset locks every control at once while the request runs. */}
      <fieldset className={styles.fields} disabled={pending}>
        <FormField
          kind="text"
          id={fieldId('title')}
          label="Title"
          hint={`A short summary. ${TEXT_LIMITS.title.min}–${TEXT_LIMITS.title.max} characters.`}
          required
          autoComplete="off"
          data-autofocus={autoFocus || undefined}
          value={values.title}
          error={errorFor('title')}
          onChange={(event) => change('title', event.target.value)}
          onBlur={() => blur('title')}
        />
        <FormField
          kind="textarea"
          id={fieldId('description')}
          label="Description"
          hint="What happened, what is affected and what has been tried. Up to 10,000 characters."
          required
          rows={8}
          value={values.description}
          error={errorFor('description')}
          onChange={(event) => change('description', event.target.value)}
          onBlur={() => blur('description')}
        />
        <div className={styles.row}>
          <FormField
            kind="select"
            id={fieldId('severity')}
            label="Severity"
            placeholder="Choose a severity"
            options={SEVERITY_OPTIONS}
            required
            value={values.severity}
            error={errorFor('severity')}
            onChange={(event) => change('severity', event.target.value)}
            onBlur={() => blur('severity')}
          />
          <FormField
            kind="text"
            id={fieldId('affected_service')}
            label="Affected service"
            hint={`For example payments-api. Up to ${TEXT_LIMITS.affected_service.max} characters.`}
            required
            autoComplete="off"
            value={values.affected_service}
            error={errorFor('affected_service')}
            onChange={(event) => change('affected_service', event.target.value)}
            onBlur={() => blur('affected_service')}
          />
        </div>
      </fieldset>

      <div className={styles.actions}>
        <Button type="submit" loading={pending}>
          {submitLabel}
        </Button>
        {typeof cancel === 'string' ? (
          <ButtonLink to={cancel} variant="secondary">
            Cancel
          </ButtonLink>
        ) : (
          <Button variant="secondary" onClick={cancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  )
}
