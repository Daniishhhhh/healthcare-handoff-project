import React, { useState } from 'react'
import { api } from '../../api/client'
import { CONFLICT_MESSAGE, errorMessage, isVersionConflict } from '../../api/errors'
import { useAuth } from '../../hooks/useAuth'
import { useResource } from '../../hooks/useResource'
import type { Handoff, Patient, Priority, UpdateHandoffRequest } from '../../types'
import {
  fromLocalInput,
  INVALID_DATE_MESSAGE,
  isValidLocalInput,
  MAX_LOCAL_INPUT,
  PRIORITY_LABELS,
  toLocalInput,
} from '../../utils/format'
import { useBlockClose } from '../../hooks/useBlockClose'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'
import { UserPicker, type PickedUser } from '../common/UserPicker'

interface HandoffFormProps {
  /** Edit this draft; omit to create a new handoff. */
  draft?: Handoff
  onSaved: () => void
  /** The draft on screen is out of date: close, reload and show the message. */
  onStale?: (message: string) => void
  onCancel: () => void
}

/** Every patient in scope: the server returns at most 100 at a time. */
async function loadPatients() {
  // By id: a patient added meanwhile can shift a row onto the next page.
  const found = new Map<string, Patient>()
  let offset = 0
  for (;;) {
    const page = await api.listPatients({ limit: 100, offset })
    for (const patient of page.items) found.set(patient.id, patient)
    offset += page.items.length
    if (page.items.length === 0 || offset >= page.total) return [...found.values()]
  }
}

function PatientSelect({ value, onChange }: { value: string; onChange: (id: string) => void }) {
  const { data, error } = useResource(loadPatients)

  return (
    <Field label="Patient *" hint={error || undefined}>
      {(props) => (
        <select
          {...props}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="input-base"
          required
        >
          <option value="">Select a patient</option>
          {data?.map((patient) => (
            <option key={patient.id} value={patient.id}>
              {patient.name} (MRN: {patient.mrn})
            </option>
          ))}
        </select>
      )}
    </Field>
  )
}

const TEXT_FIELDS = [
  { name: 'pending_tests', label: 'Pending Tests', max: 1000 },
  { name: 'medication_changes', label: 'Medication Changes', max: 1000 },
  { name: 'additional_notes', label: 'Additional Notes', max: 2000 },
] as const

function initialValues(draft?: Handoff) {
  return {
    priority: draft?.priority ?? ('MEDIUM' as Priority),
    diagnosis_summary: draft?.diagnosis_summary ?? '',
    follow_up_deadline: toLocalInput(draft?.follow_up_deadline ?? null),
    pending_tests: draft?.pending_tests ?? '',
    medication_changes: draft?.medication_changes ?? '',
    additional_notes: draft?.additional_notes ?? '',
  }
}

export const HandoffForm: React.FC<HandoffFormProps> = ({
  draft,
  onSaved,
  onStale,
  onCancel,
}) => {
  const { user } = useAuth()
  // The draft as it was when the form opened: its version is what was edited.
  const [original] = useState(draft)
  const [values, setValues] = useState(() => initialValues(draft))
  const [patientId, setPatientId] = useState('')
  const [receiver, setReceiver] = useState<PickedUser | null>(
    draft ? { id: draft.assigned_to, email: draft.assigned_to_email ?? draft.assigned_to } : null,
  )
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  useBlockClose(isLoading)

  const set = (name: keyof typeof values, value: string) =>
    setValues((prev) => ({ ...prev, [name]: value }))

  const save = () => {
    const receiverId = receiver!.id
    if (!original) {
      return api.createHandoff({
        patient_id: patientId,
        assigned_to: receiverId,
        priority: values.priority,
        diagnosis_summary: values.diagnosis_summary,
        follow_up_deadline: fromLocalInput(values.follow_up_deadline),
        pending_tests: values.pending_tests || undefined,
        medication_changes: values.medication_changes || undefined,
        additional_notes: values.additional_notes || undefined,
      })
    }

    // Send only what changed.
    const before = initialValues(original)
    const changes: UpdateHandoffRequest = { expected_version: original.version }
    if (receiverId !== original.assigned_to) changes.assigned_to = receiverId
    if (values.priority !== before.priority) changes.priority = values.priority
    if (values.diagnosis_summary !== before.diagnosis_summary) {
      changes.diagnosis_summary = values.diagnosis_summary
    }
    if (values.follow_up_deadline !== before.follow_up_deadline) {
      changes.follow_up_deadline = fromLocalInput(values.follow_up_deadline)
    }
    for (const { name } of TEXT_FIELDS) {
      if (values[name] !== before[name]) changes[name] = values[name]
    }
    return api.updateHandoff(original.id, changes)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const deadline = values.follow_up_deadline
    // An untouched deadline is not sent, so it is not checked either.
    const changed = !original || deadline !== initialValues(original).follow_up_deadline
    if (changed && !isValidLocalInput(deadline)) {
      setError(`Follow-up Deadline: ${INVALID_DATE_MESSAGE}`)
      return
    }
    setIsLoading(true)
    setError('')
    try {
      const saved = await save()
      if (original && saved.assigned_to !== receiver!.id) {
        onStale?.('Saved, but the server did not change the receiver.')
      } else {
        onSaved()
      }
    } catch (err) {
      if (isVersionConflict(err) && onStale) {
        onStale(CONFLICT_MESSAGE)
        return
      }
      setError(errorMessage(err))
      setIsLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <ErrorMessage message={error} />

      {!original && <PatientSelect value={patientId} onChange={setPatientId} />}

      <UserPicker label="Receiver" value={receiver} onChange={setReceiver} excludeId={user?.id} />

      <Field label="Priority *">
        {(props) => (
          <select
            {...props}
            value={values.priority}
            onChange={(e) => set('priority', e.target.value)}
            className="input-base"
            required
          >
            {Object.entries(PRIORITY_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        )}
      </Field>

      <Field label="Diagnosis Summary *" hint={`${values.diagnosis_summary.length}/500`}>
        {(props) => (
          <textarea
            {...props}
            value={values.diagnosis_summary}
            onChange={(e) => set('diagnosis_summary', e.target.value)}
            className="input-base"
            rows={3}
            maxLength={500}
            required
          />
        )}
      </Field>

      <Field label="Follow-up Deadline *" hint="Your local time.">
        {(props) => (
          <input
            {...props}
            type="datetime-local"
            max={MAX_LOCAL_INPUT}
            value={values.follow_up_deadline}
            onChange={(e) => set('follow_up_deadline', e.target.value)}
            className="input-base"
            required
          />
        )}
      </Field>

      {TEXT_FIELDS.map(({ name, label, max }) => (
        <Field key={name} label={label}>
          {(props) => (
            <textarea
              {...props}
              value={values[name]}
              onChange={(e) => set(name, e.target.value)}
              className="input-base"
              rows={2}
              maxLength={max}
            />
          )}
        </Field>
      ))}

      <div className="flex gap-2">
        <Button type="submit" isLoading={isLoading} className="flex-1">
          {original ? 'Save Changes' : 'Create Handoff'}
        </Button>
        <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
