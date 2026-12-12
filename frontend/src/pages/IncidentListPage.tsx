import { Link, useSearchParams } from 'react-router'
import { ApiError } from '../api/errors.ts'
import { Button } from '../components/Button.tsx'
import { ButtonLink } from '../components/ButtonLink.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { ErrorState } from '../components/ErrorState.tsx'
import { FormField } from '../components/FormField.tsx'
import { LoadingState } from '../components/LoadingState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'
import { StatusBadge } from '../components/StatusBadge.tsx'
import { useIncidents } from '../hooks/useIncidents.ts'
import { formatDate } from '../lib/dates.ts'
import {
  hasActiveFilters,
  pageRange,
  parseListParams,
  withFilter,
  withOffset,
  withoutFilters,
  type IncidentListView,
} from '../lib/incidentListParams.ts'
import {
  SEVERITY_OPTIONS,
  SEVERITY_PRESENTATION,
  STATUS_OPTIONS,
  STATUS_PRESENTATION,
} from '../lib/incidentPresentation.ts'
import type { IncidentPage } from '../types/api.ts'
import styles from './IncidentListPage.module.css'

/** Only ApiError carries a safe message; anything else gets generic text. */
function toErrorProps(error: Error) {
  if (error instanceof ApiError) {
    return { message: error.message, requestId: error.requestId }
  }
  return { message: 'Something went wrong. Please try again.' }
}

export function IncidentListPage() {
  // The URL is the single source of truth for filters and pagination (T7 decision 1).
  const [searchParams, setSearchParams] = useSearchParams()
  const view = parseListParams(searchParams)
  const filtered = hasActiveFilters(view)

  const { data, error, isPending, isFetching, isPlaceholderData, refetch } = useIncidents(view)

  const clearFilters = () => setSearchParams(withoutFilters(searchParams))

  let content
  // While a retry runs the query stays in the error state, so show loading explicitly.
  if (isPending || (error && isFetching)) {
    content = <LoadingState label="Loading incidents…" />
  } else if (error) {
    content = (
      <ErrorState
        title="Could not load incidents"
        {...toErrorProps(error)}
        onRetry={() => void refetch()}
      />
    )
  } else if (data.items.length === 0) {
    content = (
      <ListEmptyState
        page={data}
        filtered={filtered}
        onClearFilters={clearFilters}
        onFirstPage={() => setSearchParams(withOffset(searchParams, 0))}
      />
    )
  } else {
    content = (
      <>
        <IncidentTable page={data} stale={isPlaceholderData} />
        <Pagination
          page={data}
          // The previous page's numbers are on screen until the next one arrives: wait for it.
          disabled={isPlaceholderData}
          onChange={(offset) => setSearchParams(withOffset(searchParams, offset))}
        />
      </>
    )
  }

  return (
    <>
      <PageHeader
        title="Incidents"
        description="Track, filter and review technical incidents across your systems."
        actions={<ButtonLink to="/incidents/new">New incident</ButtonLink>}
      />

      <Filters
        view={view}
        filtered={filtered}
        onChange={(name, value) => setSearchParams(withFilter(searchParams, name, value))}
        onClear={clearFilters}
      />

      {content}
    </>
  )
}

interface FiltersProps {
  view: IncidentListView
  filtered: boolean
  onChange: (name: 'status' | 'severity', value: string) => void
  onClear: () => void
}

function Filters({ view, filtered, onChange, onClear }: FiltersProps) {
  return (
    <form
      className={styles.filters}
      aria-label="Filter incidents"
      // Filters apply on change; there is nothing to submit.
      onSubmit={(event) => event.preventDefault()}
    >
      <FormField
        kind="select"
        id="filter-status"
        label="Status"
        placeholder="All statuses"
        options={STATUS_OPTIONS}
        value={view.status ?? ''}
        onChange={(event) => onChange('status', event.target.value)}
      />
      <FormField
        kind="select"
        id="filter-severity"
        label="Severity"
        placeholder="All severities"
        options={SEVERITY_OPTIONS}
        value={view.severity ?? ''}
        onChange={(event) => onChange('severity', event.target.value)}
      />
      {filtered && (
        <Button variant="secondary" className={styles.clear} onClick={onClear}>
          Clear filters
        </Button>
      )}
    </form>
  )
}

interface IncidentTableProps {
  page: IncidentPage
  /** True while the next page or filter loads and the previous rows are still shown. */
  stale: boolean
}

function IncidentTable({ page, stale }: IncidentTableProps) {
  return (
    // The wrapper scrolls on narrow screens, so the table never widens the page.
    <div className={styles.tableWrapper} aria-busy={stale || undefined}>
      <table className={`${styles.table} ${stale ? styles.stale : ''}`}>
        <caption className={styles.visuallyHidden}>Incidents, newest first</caption>
        <thead>
          <tr>
            <th scope="col">Title</th>
            <th scope="col">Severity</th>
            <th scope="col">Status</th>
            <th scope="col">Affected service</th>
            <th scope="col">Created</th>
          </tr>
        </thead>
        <tbody>
          {page.items.map((incident) => (
            <tr key={incident.id}>
              <th scope="row" className={styles.titleCell}>
                <Link to={`/incidents/${incident.id}`}>{incident.title}</Link>
              </th>
              <td>
                <StatusBadge {...SEVERITY_PRESENTATION[incident.severity]} />
              </td>
              <td>
                <StatusBadge {...STATUS_PRESENTATION[incident.status]} />
              </td>
              <td>{incident.affected_service}</td>
              <td className={styles.nowrap}>
                <time dateTime={incident.created_at}>{formatDate(incident.created_at)}</time>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

interface PaginationProps {
  page: IncidentPage
  disabled: boolean
  onChange: (offset: number) => void
}

function Pagination({ page, disabled, onChange }: PaginationProps) {
  const { from, to, total, hasPrevious, hasNext } = pageRange({
    offset: page.offset,
    limit: page.limit,
    total: page.total,
    itemCount: page.items.length,
  })

  return (
    <nav className={styles.pagination} aria-label="Pagination">
      {/* Announced when the page changes, without moving focus. */}
      <p className={styles.range} aria-live="polite">
        Showing {from}–{to} of {total}
      </p>
      <div className={styles.pageButtons}>
        <Button
          variant="secondary"
          disabled={disabled || !hasPrevious}
          onClick={() => onChange(Math.max(0, page.offset - page.limit))}
        >
          Previous
        </Button>
        <Button
          variant="secondary"
          disabled={disabled || !hasNext}
          onClick={() => onChange(page.offset + page.limit)}
        >
          Next
        </Button>
      </div>
    </nav>
  )
}

interface ListEmptyStateProps {
  page: IncidentPage
  filtered: boolean
  onClearFilters: () => void
  onFirstPage: () => void
}

/** Three different reasons for an empty table, each with its own next step. */
function ListEmptyState({ page, filtered, onClearFilters, onFirstPage }: ListEmptyStateProps) {
  // An offset past the end (a stale link, or the last item was resolved away from a filter).
  if (page.total > 0) {
    return (
      <EmptyState
        title="This page is empty"
        description={`There are ${page.total} matching incidents, but none on this page.`}
        action={<Button onClick={onFirstPage}>Go to first page</Button>}
      />
    )
  }

  if (filtered) {
    return (
      <EmptyState
        title="No incidents match these filters"
        description="Try a different status or severity, or clear the filters to see every incident."
        action={<Button onClick={onClearFilters}>Clear filters</Button>}
      />
    )
  }

  return (
    <EmptyState
      title="No incidents yet"
      description="Incidents you report will appear here with their severity and status."
      action={<ButtonLink to="/incidents/new">New incident</ButtonLink>}
    />
  )
}
