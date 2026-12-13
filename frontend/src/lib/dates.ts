// Formatters are built once: creating an Intl.DateTimeFormat is expensive, and a table
// formats one date per row. `undefined` locale means the user's browser locale.

const dateFormatter = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })

const dateTimeFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

/**
 * Formats an ISO 8601 string from the API in the user's locale and time zone.
 * An unparseable value is returned as is: `format` would throw a RangeError on an Invalid Date.
 */
function formatWith(formatter: Intl.DateTimeFormat, iso: string): string {
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? iso : formatter.format(date)
}

/** "Dec 12, 2026". For dense views such as the incident list. */
export function formatDate(iso: string): string {
  return formatWith(dateFormatter, iso)
}

/** "Dec 12, 2026, 3:45 PM". For the detail page. */
export function formatDateTime(iso: string): string {
  return formatWith(dateTimeFormatter, iso)
}
