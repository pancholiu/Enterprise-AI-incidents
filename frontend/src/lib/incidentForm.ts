import type { Incident, IncidentCreate, IncidentSeverity, IncidentUpdate } from '../types/api.ts'

/**
 * What the form holds while the user types. Text is kept as typed (untrimmed) and
 * `severity` can be empty until the user picks one. Keys match the API field names,
 * so server `details` map onto fields without translation.
 */
export interface IncidentFormValues {
  title: string
  description: string
  severity: IncidentSeverity | ''
  affected_service: string
}

export type IncidentFormField = keyof IncidentFormValues

/** Display and focus order. The first invalid field in this order gets focus on submit. */
export const INCIDENT_FORM_FIELDS: readonly IncidentFormField[] = [
  'title',
  'description',
  'severity',
  'affected_service',
]

export type IncidentFormErrors = Partial<Record<IncidentFormField, string>>

export const EMPTY_INCIDENT_FORM: IncidentFormValues = {
  title: '',
  description: '',
  severity: '',
  affected_service: '',
}

export function formValuesFrom(incident: Incident): IncidentFormValues {
  return {
    title: incident.title,
    description: incident.description,
    severity: incident.severity,
    affected_service: incident.affected_service,
  }
}

/** Length limits of backend/app/schemas/incidents.py, applied after trimming. */
export const TEXT_LIMITS = {
  title: { min: 3, max: 200 },
  description: { min: 1, max: 10_000 },
  affected_service: { min: 1, max: 100 },
} as const

const FIELD_NAMES = {
  title: 'Title',
  description: 'Description',
  affected_service: 'Affected service',
} as const

/**
 * Counts characters the way Python does (code points), not UTF-16 units like `String.length`:
 * an emoji is 1 character for the backend but 2 for `.length`, which would make the two disagree.
 */
function characterCount(value: string): number {
  return [...value].length
}

function validateText(field: keyof typeof TEXT_LIMITS, value: string): string | undefined {
  const { min, max } = TEXT_LIMITS[field]
  const length = characterCount(value.trim())
  const name = FIELD_NAMES[field]
  if (length === 0) return `${name} is required.`
  if (length < min) return `${name} must be at least ${min} characters.`
  if (length > max) return `${name} must be at most ${max.toLocaleString('en-US')} characters.`
  return undefined
}

/** Client-side rules, mirroring the backend so most mistakes never cost a request. */
export function validateIncidentForm(values: IncidentFormValues): IncidentFormErrors {
  const errors: IncidentFormErrors = {}
  const title = validateText('title', values.title)
  if (title) errors.title = title
  const description = validateText('description', values.description)
  if (description) errors.description = description
  if (values.severity === '') errors.severity = 'Choose a severity.'
  const service = validateText('affected_service', values.affected_service)
  if (service) errors.affected_service = service
  return errors
}

export function hasErrors(errors: IncidentFormErrors): boolean {
  return Object.keys(errors).length > 0
}

/**
 * The POST body. Call only with values that passed `validateIncidentForm`.
 * Text is trimmed so what the user sees after saving is what was validated.
 */
export function toCreateBody(values: IncidentFormValues): IncidentCreate {
  if (values.severity === '') throw new Error('toCreateBody called with an invalid form')
  return {
    title: values.title.trim(),
    description: values.description.trim(),
    severity: values.severity,
    affected_service: values.affected_service.trim(),
  }
}

/**
 * The PATCH body: only the fields that differ from `initial` (T7 decision 6).
 * `initial` is what the form started from, not the latest server copy, so a field the user
 * did not touch is never sent and cannot overwrite someone else's change to it.
 * Returns `{}` when nothing changed; the caller then skips the request.
 */
export function changedFields(
  initial: IncidentFormValues,
  values: IncidentFormValues,
): IncidentUpdate {
  const body = toCreateBody(values)
  const changes: IncidentUpdate = {}
  if (body.title !== initial.title.trim()) changes.title = body.title
  if (body.description !== initial.description.trim()) changes.description = body.description
  if (body.severity !== initial.severity) changes.severity = body.severity
  if (body.affected_service !== initial.affected_service.trim()) {
    changes.affected_service = body.affected_service
  }
  return changes
}
