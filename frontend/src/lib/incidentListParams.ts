import {
  INCIDENT_SEVERITIES,
  INCIDENT_STATUSES,
  type IncidentListParams,
  type IncidentSeverity,
  type IncidentStatus,
} from '../types/api.ts'

/** Rows per page. Sent explicitly, so the page maths never depends on the backend default. */
export const PAGE_SIZE = 20

/** The list view as the URL describes it. `limit` is always set, `offset` is always ≥ 0. */
export interface IncidentListView {
  status?: IncidentStatus
  severity?: IncidentSeverity
  limit: number
  offset: number
}

function isOneOf<T extends string>(values: readonly T[], value: string | null): value is T {
  return value !== null && (values as readonly string[]).includes(value)
}

/** A non-negative integer, or 0. Rejects "-5", "1.5", "abc", "" and "1e3". */
function parseOffset(value: string | null): number {
  if (value === null || !/^\d+$/.test(value)) return 0
  const offset = Number(value)
  return Number.isSafeInteger(offset) ? offset : 0
}

/**
 * Reads the list view from the URL. URL values are untrusted (typed, edited or shared), so
 * anything invalid falls back to the default instead of reaching the API as a 422:
 * `?status=banana` means "all statuses", `?offset=-5` means the first page.
 *
 * Unset filters are left out rather than set to `undefined`, so the result is a stable query key.
 */
export function parseListParams(search: URLSearchParams): IncidentListView {
  const view: IncidentListView = { limit: PAGE_SIZE, offset: parseOffset(search.get('offset')) }

  const status = search.get('status')
  if (isOneOf(INCIDENT_STATUSES, status)) view.status = status

  const severity = search.get('severity')
  if (isOneOf(INCIDENT_SEVERITIES, severity)) view.severity = severity

  return view
}

export function hasActiveFilters(view: IncidentListParams): boolean {
  return view.status !== undefined || view.severity !== undefined
}

/**
 * Writes a filter into the URL params. Changing a filter changes the result set, so the
 * current offset would point into a different list: it is reset to the first page.
 * An empty value removes the filter. Returns a new object; `search` is not changed.
 */
export function withFilter(
  search: URLSearchParams,
  name: 'status' | 'severity',
  value: string,
): URLSearchParams {
  const next = new URLSearchParams(search)
  if (value) next.set(name, value)
  else next.delete(name)
  next.delete('offset')
  return next
}

/** Removes every filter and returns to the first page. Unrelated params are kept. */
export function withoutFilters(search: URLSearchParams): URLSearchParams {
  const next = new URLSearchParams(search)
  next.delete('status')
  next.delete('severity')
  next.delete('offset')
  return next
}

/** Writes the offset into the URL params. The first page has no `offset`, to keep URLs clean. */
export function withOffset(search: URLSearchParams, offset: number): URLSearchParams {
  const next = new URLSearchParams(search)
  if (offset > 0) next.set('offset', String(offset))
  else next.delete('offset')
  return next
}

export interface PageRange {
  /** 1-based index of the first row shown; 0 when the page is empty. */
  from: number
  /** 1-based index of the last row shown. */
  to: number
  total: number
  hasPrevious: boolean
  hasNext: boolean
}

/** "Showing `from`–`to` of `total`", from the values the backend actually used. */
export function pageRange(page: {
  offset: number
  limit: number
  total: number
  itemCount: number
}): PageRange {
  const { offset, limit, total, itemCount } = page
  return {
    from: itemCount > 0 ? offset + 1 : 0,
    to: offset + itemCount,
    total,
    hasPrevious: offset > 0,
    hasNext: offset + limit < total,
  }
}
