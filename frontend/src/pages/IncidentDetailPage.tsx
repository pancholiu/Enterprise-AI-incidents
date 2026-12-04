import { useParams } from 'react-router'

export function IncidentDetailPage() {
  const { id } = useParams()

  return <h1>Incident {id}</h1>
}
