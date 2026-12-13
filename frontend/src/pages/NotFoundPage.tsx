import { ButtonLink } from '../components/ButtonLink.tsx'
import { EmptyState } from '../components/EmptyState.tsx'
import { PageHeader } from '../components/PageHeader.tsx'

export function NotFoundPage() {
  return (
    <>
      <PageHeader title="Page not found" />

      <EmptyState
        title="This page does not exist"
        description="The address may be mistyped, or the page may have moved."
        action={<ButtonLink to="/">Back to Overview</ButtonLink>}
      />
    </>
  )
}
