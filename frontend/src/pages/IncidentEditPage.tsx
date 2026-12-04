import { useParams } from 'react-router'

export function IncidentEditPage() {
  const { id } = useParams()

  return <h1>Edit incident {id}</h1>
}
