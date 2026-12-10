import { useParams } from 'react-router'
import { ButtonLink } from '../components/ButtonLink.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'

export function IncidentDetailPage() {
  const { id } = useParams()

  return (
    <>
      <PageHeader
        title={`Incident ${id}`}
        description="Full details and history of a single incident."
        actions={
          <ButtonLink to={`/incidents/${id}/edit`} variant="secondary">
            Edit incident
          </ButtonLink>
        }
      />

      <EmptyState
        title="Incident details coming soon"
        description="The description, severity, status, affected system and timeline of this incident will appear here."
        action={
          <ButtonLink to="/incidents" variant="secondary">
            Back to incidents
          </ButtonLink>
        }
      />
    </>
  )
}
