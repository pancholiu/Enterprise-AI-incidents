import { Link } from 'react-router'
import { ApiError } from '../api/errors.ts'
import { Card } from '../components/Card.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { ErrorState } from '../components/ErrorState.tsx'
import { LoadingState } from '../components/LoadingState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'
import { StatusBadge, type StatusTone } from '../components/StatusBadge.tsx'
import { useAppInfo } from '../hooks/useAppInfo.ts'
import { useReadiness } from '../hooks/useReadiness.ts'
import styles from './OverviewPage.module.css'

const ENVIRONMENT_TONE: Record<string, StatusTone> = {
  development: 'info',
  test: 'neutral',
  production: 'warning',
}

/** Only ApiError carries a safe message; anything else gets generic text. */
function toErrorProps(error: Error) {
  if (error instanceof ApiError) {
    return { message: error.message, requestId: error.requestId }
  }
  return { message: 'Something went wrong. Please try again.' }
}

export function OverviewPage() {
  return (
    <>
      <PageHeader
        title="Overview"
        description="Backend status and application details at a glance."
        actions={
          <Link to="/incidents/new" className={styles.primaryAction}>
            New incident
          </Link>
        }
      />

      <div className={styles.grid}>
        <ReadinessCard />
        <ApplicationCard />
      </div>

      <EmptyState
        title="Incident metrics coming soon"
        description="Open incidents, mean time to resolve and trends will appear here once incident management is available."
      />
    </>
  )
}

function ReadinessCard() {
  const { data, error, isPending, isFetching, refetch } = useReadiness()

  let content
  // While a retry runs the query stays in the error state, so show loading explicitly.
  if (isPending || (error && isFetching)) {
    content = <LoadingState label="Checking readiness…" />
  } else if (error) {
    content = (
      <ErrorState
        title="Could not check readiness"
        {...toErrorProps(error)}
        onRetry={() => void refetch()}
      />
    )
  } else {
    const ready = data.status === 'ready'
    content = (
      <dl className={styles.details}>
        <div className={styles.row}>
          <dt>Status</dt>
          <dd>
            <StatusBadge
              tone={ready ? 'success' : 'danger'}
              label={ready ? 'Ready' : 'Not ready'}
            />
          </dd>
        </div>
        <div className={styles.row}>
          <dt>Database</dt>
          <dd>
            <StatusBadge
              tone={data.checks.database === 'ok' ? 'success' : 'danger'}
              label={data.checks.database === 'ok' ? 'OK' : 'Unavailable'}
            />
          </dd>
        </div>
        <div className={styles.row}>
          <dt>Endpoint</dt>
          <dd>
            <code>GET /ready</code>
          </dd>
        </div>
      </dl>
    )
  }

  return <Card title="Readiness">{content}</Card>
}

function ApplicationCard() {
  const { data, error, isPending, isFetching, refetch } = useAppInfo()

  let content
  if (isPending || (error && isFetching)) {
    content = <LoadingState label="Loading application info…" />
  } else if (error) {
    content = (
      <ErrorState
        title="Could not load application info"
        {...toErrorProps(error)}
        onRetry={() => void refetch()}
      />
    )
  } else {
    content = (
      <dl className={styles.details}>
        <div className={styles.row}>
          <dt>Name</dt>
          <dd>{data.name}</dd>
        </div>
        <div className={styles.row}>
          <dt>Version</dt>
          <dd>
            <code>{data.version}</code>
          </dd>
        </div>
        <div className={styles.row}>
          <dt>Environment</dt>
          <dd>
            <StatusBadge
              tone={ENVIRONMENT_TONE[data.environment] ?? 'neutral'}
              label={data.environment}
            />
          </dd>
        </div>
      </dl>
    )
  }

  return <Card title="Application">{content}</Card>
}
