import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useCreateIncident } from '../hooks/useIncidents.ts'
import { EMPTY_INCIDENT_FORM, toCreateBody } from '../lib/incidentForm.ts'
import type { Incident } from '../types/api.ts'
import { Button } from './Button.tsx'
import { Dialog } from './Dialog.tsx'
import { IncidentForm } from './IncidentForm.tsx'

/**
 * "New incident": opens the create form in a modal dialog over the current page,
 * so reporting an incident does not lose the user's place (filters, page).
 * After saving, the dialog closes and the app opens the new incident.
 */
export function NewIncidentButton({ variant }: { variant?: 'primary' | 'secondary' }) {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const close = () => setOpen(false)

  const handleCreated = (incident: Incident) => {
    close()
    void navigate(`/incidents/${incident.id}`)
  }

  return (
    <>
      <Button variant={variant} aria-haspopup="dialog" onClick={() => setOpen(true)}>
        New incident
      </Button>
      <Dialog
        open={open}
        onClose={close}
        title="New incident"
        description="Report a technical incident so it can be investigated and resolved."
      >
        <CreateIncidentForm onCancel={close} onCreated={handleCreated} />
      </Dialog>
    </>
  )
}

interface CreateIncidentFormProps {
  onCancel: () => void
  onCreated: (incident: Incident) => void
}

/**
 * Mounted only while the dialog is open, so the mutation lives with it: closing the dialog
 * discards an old error, and the next opening starts clean.
 */
function CreateIncidentForm({ onCancel, onCreated }: CreateIncidentFormProps) {
  const create = useCreateIncident()

  return (
    <IncidentForm
      initialValues={EMPTY_INCIDENT_FORM}
      submitLabel="Create incident"
      cancel={onCancel}
      autoFocus
      pending={create.isPending}
      error={create.error}
      onSubmit={(values) => create.mutate(toCreateBody(values), { onSuccess: onCreated })}
    />
  )
}
