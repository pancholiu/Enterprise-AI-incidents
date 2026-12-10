import { useParams } from 'react-router'
import { ButtonLink } from '../components/ButtonLink.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'

export function IncidentEditPage() {
  const { id } = useParams()

  return (
    <>
      <PageHeader
        title={`Edit incident ${id}`}
        description="Update the details or status of an existing incident."
      />

      <EmptyState
        title="Edit form coming soon"
        description="A form prefilled with this incident's details, for updating its severity, status and description, will appear here."
        action={
          <ButtonLink to={`/incidents/${id}`} variant="secondary">
            Back to incident
          </ButtonLink>
        }
      />
    </>
  )
}
