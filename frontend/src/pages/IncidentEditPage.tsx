import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { errorStateProps } from '../api/errors.ts'
import { isIncidentNotFound } from '../api/incidents.ts'
import { ButtonLink } from '../components/ButtonLink.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { ErrorState } from '../components/ErrorState.tsx'
import { IncidentForm } from '../components/IncidentForm.tsx'
import { LoadingState } from '../components/LoadingState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'
import { useIncident, useUpdateIncident } from '../hooks/useIncidents.ts'
import { changedFields, formValuesFrom } from '../lib/incidentForm.ts'
import type { Incident } from '../types/api.ts'

export function IncidentEditPage() {
  // The route is /incidents/:id/edit, so `id` is always present here.
  const { id = '' } = useParams()
  const { data: incident, error, isPending, isFetching, refetch } = useIncident(id)

  // Same states as the detail page; the cache is usually warm when coming from there.
  if (isPending || (error && isFetching)) {
    return (
      <>
        <PageHeader title="Edit incident" />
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
            action={
              <ButtonLink to="/incidents" variant="secondary">
                Back to incidents
              </ButtonLink>
            }
          />
        </>
      )
    }
    return (
      <>
        <PageHeader title="Edit incident" />
        <ErrorState
          title="Could not load this incident"
          {...errorStateProps(error)}
          onRetry={() => void refetch()}
        />
      </>
    )
  }

  return <EditIncident incident={incident} />
}

/**
 * Mounted only once the incident has loaded, so the form starts from real values. The starting
 * values are frozen here: a background refetch must neither reset what the user typed nor change
 * the baseline the PATCH diff is computed against.
 */
function EditIncident({ incident }: { incident: Incident }) {
  const navigate = useNavigate()
  const update = useUpdateIncident(incident.id)
  const [initialValues] = useState(() => formValuesFrom(incident))
  const detailPath = `/incidents/${incident.id}`

  // `replace`: after saving, Back skips the form and returns to where the user came from.
  const openDetail = () => navigate(detailPath, { replace: true })

  return (
    <>
      <PageHeader
        title="Edit incident"
        description="Update the title, description, severity or affected service. Change the status from the incident page."
      />

      <IncidentForm
        initialValues={initialValues}
        submitLabel="Save changes"
        cancel={detailPath}
        pending={update.isPending}
        error={update.error}
        onSubmit={(values) => {
          const changes = changedFields(initialValues, values)
          // Nothing changed: there is nothing to save, so no request (T7 decision 6).
          if (Object.keys(changes).length === 0) {
            openDetail()
            return
          }
          update.mutate(changes, { onSuccess: openDetail })
        }}
      />
    </>
  )
}
