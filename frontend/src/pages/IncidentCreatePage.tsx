import { ButtonLink } from '../components/ButtonLink.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'

export function IncidentCreatePage() {
  return (
    <>
      <PageHeader
        title="New incident"
        description="Report a technical incident so it can be investigated and resolved."
      />

      <EmptyState
        title="Incident form coming soon"
        description="A form to record the title, description, severity and affected system of a new incident will appear here."
        action={
          <ButtonLink to="/incidents" variant="secondary">
            Back to incidents
          </ButtonLink>
        }
      />
    </>
  )
}
