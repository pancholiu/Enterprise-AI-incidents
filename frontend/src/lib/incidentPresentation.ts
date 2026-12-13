import type { StatusTone } from '../components/StatusBadge.tsx'
import {
  INCIDENT_SEVERITIES,
  INCIDENT_STATUSES,
  type IncidentSeverity,
  type IncidentStatus,
} from '../types/api.ts'

/** How an enum value is shown: the text the user reads and the badge colour. */
export interface Presentation {
  label: string
  tone: StatusTone
}

/** A `Record` over the union, so adding a value to the backend enum is a type error here until it is mapped. */
export const SEVERITY_PRESENTATION: Record<IncidentSeverity, Presentation> = {
  low: { label: 'Low', tone: 'neutral' },
  medium: { label: 'Medium', tone: 'warning' },
  high: { label: 'High', tone: 'danger' },
}

export const STATUS_PRESENTATION: Record<IncidentStatus, Presentation> = {
  open: { label: 'Open', tone: 'info' },
  investigating: { label: 'Investigating', tone: 'warning' },
  resolved: { label: 'Resolved', tone: 'success' },
}

export interface SelectOption<T extends string = string> {
  value: T
  label: string
}

/** For filters and forms, in the display order of the `INCIDENT_*` arrays. */
export const SEVERITY_OPTIONS: readonly SelectOption<IncidentSeverity>[] = INCIDENT_SEVERITIES.map(
  (value) => ({ value, label: SEVERITY_PRESENTATION[value].label }),
)

export const STATUS_OPTIONS: readonly SelectOption<IncidentStatus>[] = INCIDENT_STATUSES.map(
  (value) => ({ value, label: STATUS_PRESENTATION[value].label }),
)
