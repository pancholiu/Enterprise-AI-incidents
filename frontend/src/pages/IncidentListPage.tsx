import { ButtonLink } from '../components/ButtonLink.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'

export function IncidentListPage() {
  return (
    <>
      <PageHeader
        title="Incidents"
        description="Track, filter and review technical incidents across your systems."
        actions={<ButtonLink to="/incidents/new">New incident</ButtonLink>}
      />

      <EmptyState
        title="Incident list coming soon"
        description="A searchable list of incidents with severity, status and owner will appear here once incident management is available."
      />
    </>
  )
}
