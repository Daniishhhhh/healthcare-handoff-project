import React, { useState } from 'react'
import { api } from '../../api/client'
import { CONFLICT_MESSAGE, errorMessage, isVersionConflict } from '../../api/errors'
import { useAuth } from '../../hooks/useAuth'
import { useResource } from '../../hooks/useResource'
import type {
  AllergyStatus,
  Handoff,
  Patient,
  Priority,
  Severity,
  UpdateHandoffRequest,
} from '../../types'
import { FACT_GROUPS, toFacts, toRows } from '../../utils/facts'
import {
  ALLERGY_STATUS_LABELS,
  fromLocalInput,
  INVALID_DATE_MESSAGE,
  isValidLocalInput,
  MAX_LOCAL_INPUT,
  PRIORITY_LABELS,
  SEVERITY_LABELS,
  toLocalInput,
} from '../../utils/format'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'
import { UserPicker, type PickedUser } from '../common/UserPicker'
import { FactRows } from './FactRows'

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
  { name: 'pending_tests', label: 'Notes on pending tests', max: 1000 },
  { name: 'medication_changes', label: 'Notes on medication changes', max: 1000 },
  { name: 'additional_notes', label: 'Additional notes', max: 2000 },
] as const

function initialValues(draft?: Handoff) {
  return {
    priority: draft?.priority ?? ('MEDIUM' as Priority),
    illness_severity: (draft?.illness_severity ?? '') as Severity | '',
    allergy_status: draft?.allergy_status ?? ('UNKNOWN' as AllergyStatus),
    diagnosis_summary: draft?.diagnosis_summary ?? '',
    follow_up_deadline: toLocalInput(draft?.follow_up_deadline ?? null),
    pending_tests: draft?.pending_tests ?? '',
    medication_changes: draft?.medication_changes ?? '',
    additional_notes: draft?.additional_notes ?? '',
  }
}

interface EditorProps {
  /** Edit this draft; omit to create a new handoff. */
  draft?: Handoff
  onSaved: (id: string) => void
  onCancel: () => void
}

export const HandoffEditor: React.FC<EditorProps> = ({ draft, onSaved, onCancel }) => {
  const { user } = useAuth()
  // The draft as it was when the form opened: its version is what was edited.
  const [original] = useState(draft)
  const [values, setValues] = useState(() => initialValues(draft))
  const [rows, setRows] = useState(() => toRows(draft?.facts))
  const [patientId, setPatientId] = useState('')
  const [receiver, setReceiver] = useState<PickedUser | null>(
    draft ? { id: draft.assigned_to, email: draft.assigned_to_email ?? draft.assigned_to } : null,
  )
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')

  const set = (name: keyof typeof values, value: string) =>
    setValues((prev) => ({ ...prev, [name]: value }))

  const save = () => {
    const receiverId = receiver!.id
    const facts = toFacts(rows)
    const severity = values.illness_severity || undefined
    if (!original) {
      return api.createHandoff({
        patient_id: patientId,
        assigned_to: receiverId,
        priority: values.priority,
        illness_severity: severity,
        allergy_status: values.allergy_status,
        facts,
        diagnosis_summary: values.diagnosis_summary,
        follow_up_deadline: fromLocalInput(values.follow_up_deadline),
        pending_tests: values.pending_tests || undefined,
        medication_changes: values.medication_changes || undefined,
        additional_notes: values.additional_notes || undefined,
      })
    }

    // Send only what changed; sending facts replaces the whole list.
    const before = initialValues(original)
    const changes: UpdateHandoffRequest = { expected_version: original.version }
    if (receiverId !== original.assigned_to) changes.assigned_to = receiverId
    if (values.priority !== before.priority) changes.priority = values.priority
    if (values.illness_severity !== before.illness_severity) changes.illness_severity = severity
    if (values.allergy_status !== before.allergy_status) {
      changes.allergy_status = values.allergy_status
    }
    if (JSON.stringify(facts) !== JSON.stringify(toFacts(toRows(original.facts)))) {
      changes.facts = facts
    }
    if (values.diagnosis_summary !== before.diagnosis_summary) {
      changes.diagnosis_summary = values.diagnosis_summary
    }
    if (values.follow_up_deadline !== before.follow_up_deadline) {
      changes.follow_up_deadline = fromLocalInput(values.follow_up_deadline)
    }
    for (const { name } of TEXT_FIELDS) {
      if (values[name] !== before[name]) changes[name] = values[name] || null
    }
    return api.updateHandoff(original.id, changes)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const deadline = values.follow_up_deadline
    // An untouched deadline is not sent, so it is not checked either.
    const changed = !original || deadline !== initialValues(original).follow_up_deadline
    if (changed && !isValidLocalInput(deadline)) {
      setError(`Follow-up deadline: ${INVALID_DATE_MESSAGE}`)
      return
    }
    setIsLoading(true)
    setError('')
    try {
      const saved = await save()
      onSaved(saved.id)
    } catch (err) {
      setError(
        isVersionConflict(err)
          ? `${CONFLICT_MESSAGE.split('.')[0]}. Reload the page before editing again.`
          : errorMessage(err),
      )
      setIsLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6 rounded-lg bg-white p-6 shadow">
      {!original && <PatientSelect value={patientId} onChange={setPatientId} />}

      <UserPicker label="Receiver" value={receiver} onChange={setReceiver} excludeId={user?.id} />

      <div className="grid gap-4 sm:grid-cols-2">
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

        <Field label="Illness severity" hint="Needed before the handoff can be submitted.">
          {(props) => (
            <select
              {...props}
              value={values.illness_severity}
              onChange={(e) => set('illness_severity', e.target.value)}
              className="input-base"
            >
              {/* A severity can be changed but not removed once saved. */}
              {!original?.illness_severity && <option value="">Not set</option>}
              {Object.entries(SEVERITY_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          )}
        </Field>
      </div>

      <Field label="Diagnosis summary *" hint={`${values.diagnosis_summary.length}/500`}>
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

      <Field label="Allergy status *">
        {(props) => (
          <select
            {...props}
            value={values.allergy_status}
            onChange={(e) => set('allergy_status', e.target.value)}
            className="input-base"
          >
            {Object.entries(ALLERGY_STATUS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {value === 'HAS_ALLERGIES' ? 'Has allergies (list them below)' : label}
              </option>
            ))}
          </select>
        )}
      </Field>

      {FACT_GROUPS.map(({ kind, title, noun, columns }) => (
        <FactRows
          key={kind}
          title={title}
          noun={noun}
          columns={columns}
          rows={rows[kind]}
          onChange={(next) => setRows((prev) => ({ ...prev, [kind]: next }))}
        />
      ))}

      <Field label="Follow-up deadline *" hint="Your local time.">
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

      <p className="text-sm text-gray-600">Tasks, including pending tests, are added on the draft page.</p>
      <ErrorMessage message={error} />
      <div className="flex gap-2">
        <Button type="submit" isLoading={isLoading} className="flex-1">
          {original ? 'Save changes' : 'Create draft'}
        </Button>
        <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
