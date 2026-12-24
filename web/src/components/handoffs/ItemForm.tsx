import React, { useState } from 'react'
import type { CreateItemRequest, HandoffItem, ItemType } from '../../types'
import { fromLocalInput, ITEM_TYPE_LABELS, MAX_LOCAL_INPUT } from '../../utils/format'
import { itemChanges, itemForm, newItemProblem } from '../../utils/items'
import { useBlockClose } from '../../hooks/useBlockClose'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

type ItemFormProps = { onCancel: () => void } & (
  | {
      item?: undefined
      /** Resolves to the error to show, or '' when the task was added. */
      onAdd: (item: CreateItemRequest) => Promise<string>
    }
  | {
      /** Correct this task of a draft. */
      item: HandoffItem
      /** Gets only what was changed. Resolves like onAdd. */
      onSave: (changes: Partial<CreateItemRequest>) => Promise<string>
    }
)

export const ItemForm: React.FC<ItemFormProps> = (props) => {
  const { onCancel } = props
  // The task as it was when the form opened: that is what is being corrected.
  const [original] = useState(props.item)
  const [values, setValues] = useState(() => itemForm(original))
  const { title, description, item_type: itemType, due_date: dueDate } = values
  const set = (name: keyof typeof values, value: string) =>
    setValues((prev) => ({ ...prev, [name]: value }))
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  useBlockClose(isLoading)

  const send = async (request: () => Promise<string>) => {
    setIsLoading(true)
    setError('')
    const failure = await request()
    if (failure) {
      setError(failure)
      setIsLoading(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (props.item === undefined) {
      const problem = newItemProblem(values, Date.now())
      if (problem) return setError(problem)
      void send(() =>
        props.onAdd({
          title,
          description: description || undefined,
          item_type: itemType,
          due_date: dueDate ? fromLocalInput(dueDate) : undefined,
        }),
      )
    } else {
      const { changes, error: problem } = itemChanges(original!, values, Date.now())
      if (!changes) return setError(problem!)
      if (Object.keys(changes).length === 0) return onCancel()
      void send(() => props.onSave(changes))
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <ErrorMessage message={error} />

      <Field label="Title *">
        {(props) => (
          <input
            {...props}
            type="text"
            value={title}
            onChange={(e) => set('title', e.target.value)}
            className="input-base"
            maxLength={255}
            required
          />
        )}
      </Field>

      <Field label="Description">
        {(props) => (
          <textarea
            {...props}
            value={description}
            onChange={(e) => set('description', e.target.value)}
            className="input-base"
            rows={2}
            maxLength={1000}
          />
        )}
      </Field>

      <Field label="Type *">
        {(props) => (
          <select
            {...props}
            value={itemType}
            onChange={(e) => set('item_type', e.target.value as ItemType)}
            className="input-base"
            required
          >
            {Object.entries(ITEM_TYPE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        )}
      </Field>

      <Field
        label={itemType === 'LAB_TEST' ? 'Due Date *' : 'Due Date'}
        hint="Your local time. A task can be corrected while the handoff is a draft, but not removed."
      >
        {(props) => (
          <input
            {...props}
            type="datetime-local"
            required={itemType === 'LAB_TEST'}
            max={MAX_LOCAL_INPUT}
            value={dueDate}
            onChange={(e) => set('due_date', e.target.value)}
            className="input-base"
          />
        )}
      </Field>

      <div className="flex gap-2">
        <Button type="submit" isLoading={isLoading} className="flex-1">
          {original ? 'Save task' : 'Add Task'}
        </Button>
        <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
