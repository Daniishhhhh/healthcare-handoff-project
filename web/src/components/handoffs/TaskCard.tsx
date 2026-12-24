import React, { useId, useState } from 'react'
import { api } from '../../api/client'
import type { Decision, Handoff, HandoffItem, ItemStatus, User } from '../../types'
import { formatDateTime, ITEM_STATUS_LABELS, ITEM_TYPE_LABELS } from '../../utils/format'
import { itemPermissions } from '../../utils/permissions'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'
import { NoteForm } from './NoteForm'
import { ReassignForm } from './ReassignForm'

/** Run one write. Resolves to the error to show, or '' on success. */
export type Run = (name: string, request: () => Promise<unknown>, success: string) => Promise<string>

const DECISIONS: [Decision, string][] = [
  ['ACCEPT', 'Accept'],
  ['DECLINE', 'Decline'],
  ['QUERY', 'Query (ask the sender)'],
]

const DecisionForm: React.FC<{
  item: HandoffItem
  held: boolean
  disabled: boolean
  onSave: (decision: Decision, note?: string) => Promise<string>
}> = ({ item, held, disabled, onSave }) => {
  const name = useId()
  // Nothing is chosen unless the user has already recorded a decision.
  const [decision, setDecision] = useState<Decision | ''>(item.pending_decision ?? '')
  const [note, setNote] = useState((item.pending_decision && item.transfer_note) || '')
  const [error, setError] = useState('')
  const needsNote = decision === 'DECLINE' || decision === 'QUERY'

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!decision) return setError('Choose accept, decline or query.')
    if (needsNote && !note.trim()) return setError('Declining or querying needs a note.')
    setError('')
    setError(await onSave(decision, note.trim() || undefined))
  }

  return (
    <form onSubmit={submit} className="space-y-2" noValidate>
      <fieldset>
        <legend className="font-medium">Your decision on "{item.title}"</legend>
        <div className="flex flex-wrap gap-4">
          {DECISIONS.map(([value, label]) => (
            <label key={value} className="flex items-center gap-2">
              <input
                type="radio"
                name={name}
                value={value}
                checked={decision === value}
                onChange={() => setDecision(value)}
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
      <Field label={needsNote ? 'Note *' : 'Note (optional)'}>
        {(props) => (
          <textarea
            {...props}
            className="input-base"
            rows={2}
            maxLength={1000}
            required={needsNote}
            value={note}
            onChange={(e) => setNote(e.target.value)}
          />
        )}
      </Field>
      <ErrorMessage message={error} />
      <Button type="submit" size="sm" disabled={disabled}>
        {held ? 'Record decision' : 'Send decision'}
      </Button>
      {held && (
        <p className="text-sm text-gray-700">
          A recorded decision takes effect when you accept the handoff. You can change it until
          then.
        </p>
      )}
    </form>
  )
}

interface TaskCardProps {
  handoffId: string
  /** The handoff's status, or null if it is not known here. */
  status: Handoff['status'] | null
  item: HandoffItem
  user: User
  nameOf: (userId: string) => string | null
  disabled: boolean
  run: Run
  /** Given to the sender of a draft. */
  onEdit?: () => void
  children?: React.ReactNode
}

export const TaskCard: React.FC<TaskCardProps> = ({
  handoffId,
  status,
  item,
  user,
  nameOf,
  disabled,
  run,
  onEdit,
  children,
}) => {
  const can = itemPermissions(item, status, user)
  const person = (id: string) => (id === user.id ? 'you' : (nameOf(id) ?? 'another user'))
  const proposedTo = item.proposed_to ? person(item.proposed_to) : null
  const transfer = {
    NONE: null,
    PROPOSED: proposedTo && `Proposed to ${proposedTo}; not yet taken`,
    ACCEPTED: 'Taken on by the current owner',
    DECLINED: 'Declined; it stays with the current owner',
    QUERIED: `Queried${proposedTo ? ` by ${proposedTo}` : ''}; waiting for the owner to answer`,
  }[item.transfer_state]
  const act = (request: () => Promise<unknown>, success: string) => run('item', request, success)
  // The forms show their own errors; a select or a lone button has nowhere else to.
  const [error, setError] = useState('')
  const actHere = async (request: () => Promise<unknown>, success: string) => {
    setError('')
    setError(await act(request, success))
  }

  return (
    <li className="space-y-3 rounded-lg border border-gray-200 bg-gray-50 p-4">
      {children}
      <div>
        <h3 className="font-medium">{item.title}</h3>
        {item.description && <p className="mt-1 text-sm text-gray-700">{item.description}</p>}
        <p className="mt-2 text-sm">
          <span className="badge-info">{ITEM_TYPE_LABELS[item.item_type]}</span>{' '}
          {item.due_date ? `Due ${formatDateTime(item.due_date)}` : 'No due date'}. Progress:{' '}
          {ITEM_STATUS_LABELS[item.status]}.
        </p>
        <p className="mt-1 text-sm font-semibold">
          Current owner:{' '}
          {item.owner_id === user.id ? `you (${user.email})` : (item.owner_email ?? 'Unknown')}
        </p>
        {transfer && <p className="text-sm">{transfer}.</p>}
        {item.transfer_note && <p className="text-sm">Note: {item.transfer_note}</p>}
        {item.reply_note && <p className="text-sm">Owner's answer: {item.reply_note}</p>}
      </div>

      {onEdit && (
        <Button variant="secondary" size="sm" disabled={disabled} onClick={onEdit}>
          Edit task "{item.title}"
        </Button>
      )}

      {can.work && (
        <Field label={`Progress of "${item.title}"`}>
          {(props) => (
            <select
              {...props}
              value={item.status}
              disabled={disabled}
              onChange={(e) =>
                void actHere(
                  () =>
                    api.updateItemStatus(
                      handoffId,
                      item.id,
                      e.target.value as ItemStatus,
                      item.version,
                    ),
                  'Task updated',
                )
              }
              className="input-base w-auto! text-sm"
            >
              {Object.entries(ITEM_STATUS_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          )}
        </Field>
      )}

      {can.decide && (
        <DecisionForm
          item={item}
          held={status === 'PENDING_REVIEW'}
          disabled={disabled}
          onSave={(decision, note) =>
            act(() => api.decideItem(handoffId, item.id, decision, note), 'Decision saved')
          }
        />
      )}

      {can.reply && (
        <NoteForm
          label={`Answer the query on "${item.title}"`}
          submitLabel="Answer and propose again"
          disabled={disabled}
          onSubmit={(note) =>
            act(() => api.replyItem(handoffId, item.id, note), 'Answer sent')
          }
        />
      )}

      {can.propose && (
        <Button
          variant="secondary"
          size="sm"
          disabled={disabled}
          onClick={() => void actHere(() => api.proposeItem(handoffId, item.id), 'Task proposed')}
        >
          Propose "{item.title}" to the other party
        </Button>
      )}

      <ErrorMessage message={error} />

      {can.reassign && (
        <ReassignForm
          label={`Reassign "${item.title}" (admin)`}
          disabled={disabled}
          onSubmit={(to, reason) =>
            act(() => api.reassignItem(handoffId, item.id, to, reason), 'Task reassigned')
          }
        />
      )}
    </li>
  )
}
