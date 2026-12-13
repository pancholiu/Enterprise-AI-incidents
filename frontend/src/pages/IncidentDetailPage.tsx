import { useId, useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router'
import { errorStateProps, fieldErrors } from '../api/errors.ts'
import { isIncidentNotFound } from '../api/incidents.ts'
import { Button } from '../components/Button.tsx'
import { ButtonLink } from '../components/ButtonLink.tsx'
import { Card } from '../components/Card.tsx'
import { Dialog } from '../components/Dialog.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { ErrorState } from '../components/ErrorState.tsx'
import { FormField } from '../components/FormField.tsx'
import { LoadingState } from '../components/LoadingState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'
import { StatusBadge } from '../components/StatusBadge.tsx'
import { useDeleteIncident, useIncident, useUpdateIncident } from '../hooks/useIncidents.ts'
import { formatDateTime } from '../lib/dates.ts'
import {
  SEVERITY_PRESENTATION,
  STATUS_OPTIONS,
  STATUS_PRESENTATION,
} from '../lib/incidentPresentation.ts'
import type { Incident, IncidentStatus } from '../types/api.ts'
import styles from './IncidentDetailPage.module.css'

const backToList = (
  <ButtonLink to="/incidents" variant="secondary">
    Back to incidents
  </ButtonLink>
)

export function IncidentDetailPage() {
  // The route is /incidents/:id, so `id` is always present here.
  const { id = '' } = useParams()
  const { data: incident, error, isPending, isFetching, refetch } = useIncident(id)

  // While a retry runs the query stays in the error state, so show loading explicitly.
  if (isPending || (error && isFetching)) {
    return (
      <>
        <PageHeader title="Incident" />
        <LoadingState label="Loading incident…" />
      </>
    )
  }

  if (error) {
    if (isIncidentNotFound(error)) {
      return (
        <>
          <PageHeader title="Incident not found" />
          <EmptyState
            title="This incident does not exist"
            description="The link may be mistyped, or the incident may have been removed."
            action={backToList}
          />
        </>
      )
    }
    return (
      <>
        <PageHeader title="Incident" />
        <ErrorState
          title="Could not load this incident"
          {...errorStateProps(error)}
          onRetry={() => void refetch()}
        />
      </>
    )
  }

  return (
    <>
      <PageHeader
        title={incident.title}
        actions={
          <>
            {backToList}
            <ButtonLink to={`/incidents/${incident.id}/edit`}>Edit incident</ButtonLink>
          </>
        }
      />

      <div className={styles.layout}>
        <div className={styles.main}>
          <Card title="Description">
            {/* pre-wrap keeps the line breaks of a multi-line description; React escapes the text. */}
            <p className={styles.description}>{incident.description}</p>
          </Card>
          {/* Last in the main column: at the bottom of the page on every screen size. */}
          <DeleteIncident incident={incident} />
        </div>

        <div className={styles.side}>
          <StatusChange incident={incident} />
          <IncidentFacts incident={incident} />
        </div>
      </div>
    </>
  )
}

function IncidentFacts({ incident }: { incident: Incident }) {
  return (
    <Card title="Details">
      <dl className={styles.facts}>
        <div>
          <dt>Severity</dt>
          <dd>
            <StatusBadge {...SEVERITY_PRESENTATION[incident.severity]} />
          </dd>
        </div>
        <div>
          <dt>Status</dt>
          <dd>
            <StatusBadge {...STATUS_PRESENTATION[incident.status]} />
          </dd>
        </div>
        <div>
          <dt>Affected service</dt>
          <dd className={styles.wrap}>{incident.affected_service}</dd>
        </div>
        <div>
          <dt>Created</dt>
          <dd>
            <time dateTime={incident.created_at}>{formatDateTime(incident.created_at)}</time>
          </dd>
        </div>
        <div>
          <dt>Last updated</dt>
          <dd>
            <time dateTime={incident.updated_at}>{formatDateTime(incident.updated_at)}</time>
          </dd>
        </div>
        {/* Set by the backend when the incident is resolved, cleared when it is reopened. */}
        {incident.resolved_at && (
          <div>
            <dt>Resolved</dt>
            <dd>
              <time dateTime={incident.resolved_at}>{formatDateTime(incident.resolved_at)}</time>
            </dd>
          </div>
        )}
        <div>
          <dt>ID</dt>
          <dd>
            <code className={styles.wrap}>{incident.id}</code>
          </dd>
        </div>
      </dl>
    </Card>
  )
}

/**
 * Changing status is a deliberate action of its own (T7 decision 2): pick a value, then confirm.
 * It sends `{ status }` only, so it can never overwrite an edit made to other fields meanwhile.
 */
function StatusChange({ incident }: { incident: Incident }) {
  const update = useUpdateIncident(incident.id)
  // `null` means "follow the server": after a save, or a refetch that changed the status,
  // the select shows the current value without remounting (which would lose focus).
  const [picked, setPicked] = useState<IncidentStatus | null>(null)
  const [announcement, setAnnouncement] = useState('')

  const selected = picked ?? incident.status
  const unchanged = selected === incident.status
  // A 422 on `status` belongs on the field; anything else is shown under the form.
  const statusError = fieldErrors(update.error).status
  const formError = update.error && !statusError ? errorStateProps(update.error) : undefined

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (unchanged || update.isPending) return
    setAnnouncement('')
    update.mutate(
      { status: selected },
      {
        onSuccess: (updated) => {
          setPicked(null)
          setAnnouncement(`Status changed to ${STATUS_PRESENTATION[updated.status].label}.`)
        },
      },
    )
  }

  return (
    <Card title="Status">
      <form className={styles.statusForm} onSubmit={handleSubmit} noValidate>
        <FormField
          kind="select"
          id="incident-status"
          label="Change status"
          options={STATUS_OPTIONS}
          value={selected}
          disabled={update.isPending}
          error={statusError}
          onChange={(event) => {
            setPicked(event.target.value as IncidentStatus)
            setAnnouncement('')
            // The old error was about the old choice; clear it once the user changes it.
            if (update.isError) update.reset()
          }}
        />
        {/* aria-disabled: after a save the status is unchanged again, and a natively disabled
            button would drop keyboard focus to <body> right after the user pressed it. */}
        <Button type="submit" loading={update.isPending} aria-disabled={unchanged}>
          Update status
        </Button>
      </form>

      {formError && (
        <div className={styles.formError} role="alert">
          <p>{formError.message}</p>
          {formError.requestId && (
            <p className={styles.requestId}>
              Request ID: <code>{formError.requestId}</code>
            </p>
          )}
        </div>
      )}

      {/* Always rendered, so screen readers pick up the text when it appears. */}
      <p className={styles.announcement} role="status">
        {announcement}
      </p>
    </Card>
  )
}

/**
 * Permanent deletion, confirmed in a dialog. Protected incidents (the sample history) show why
 * they cannot be deleted; the backend refuses them anyway (409), so this is guidance, not the guard.
 *
 * The mutation lives here, outside the dialog, so it keeps running and still navigates if the
 * dialog is dismissed (Escape) while the request is in flight.
 */
function DeleteIncident({ incident }: { incident: Incident }) {
  const navigate = useNavigate()
  const remove = useDeleteIncident(incident.id)
  const [confirming, setConfirming] = useState(false)
  const noteId = useId()
  const error = remove.error ? errorStateProps(remove.error) : undefined

  const openConfirm = () => {
    remove.reset() // An error from an earlier attempt is stale once the dialog opens again.
    setConfirming(true)
  }
  const closeConfirm = () => setConfirming(false)

  const confirmDelete = () => {
    remove.mutate(undefined, {
      // `replace`: Back must not return to the page of an incident that no longer exists.
      onSuccess: () => navigate('/incidents', { replace: true }),
    })
  }

  return (
    <Card title="Delete incident">
      <p id={noteId} className={styles.note}>
        {incident.is_protected
          ? 'This is a sample incident. Sample incidents are kept as reference history and cannot be deleted.'
          : 'Deleting removes the incident permanently. To close it, change its status to Resolved instead.'}
      </p>
      <Button
        variant="danger"
        className={styles.alignStart}
        disabled={incident.is_protected}
        aria-describedby={noteId}
        aria-haspopup="dialog"
        onClick={openConfirm}
      >
        Delete incident
      </Button>

      <Dialog
        open={confirming}
        onClose={closeConfirm}
        title="Delete this incident?"
        description={`"${incident.title}" will be deleted permanently. This cannot be undone.`}
      >
        {error && (
          <div className={styles.formError} role="alert">
            <p>{error.message}</p>
            {error.requestId && (
              <p className={styles.requestId}>
                Request ID: <code>{error.requestId}</code>
              </p>
            )}
          </div>
        )}
        <div className={styles.confirmActions}>
          <Button variant="danger" loading={remove.isPending} onClick={confirmDelete}>
            Delete incident
          </Button>
          {/* Focus starts on the safe choice, so Enter right after opening deletes nothing. */}
          <Button variant="secondary" data-autofocus onClick={closeConfirm}>
            Cancel
          </Button>
        </div>
      </Dialog>
    </Card>
  )
}
