import React, { useState } from 'react'
import type { CreateItemRequest, ItemType } from '../../types'
import {
  fromLocalInput,
  INVALID_DATE_MESSAGE,
  isValidLocalInput,
  ITEM_TYPE_LABELS,
  MAX_LOCAL_INPUT,
} from '../../utils/format'
import { useBlockClose } from '../../hooks/useBlockClose'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

interface ItemFormProps {
  /** Resolves to the error to show, or '' when the task was added. */
  onAdd: (item: CreateItemRequest) => Promise<string>
  onCancel: () => void
}

export const ItemForm: React.FC<ItemFormProps> = ({ onAdd, onCancel }) => {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [itemType, setItemType] = useState<ItemType>('FOLLOW_UP')
  const [dueDate, setDueDate] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  useBlockClose(isLoading)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (dueDate && !isValidLocalInput(dueDate)) {
      setError(`Due Date: ${INVALID_DATE_MESSAGE}`)
      return
    }
    // The gate blocks both of these, and a saved task cannot be edited or removed.
    if (itemType === 'LAB_TEST' && !dueDate) {
      setError('A lab test needs a due date.')
      return
    }
    if (dueDate && new Date(dueDate).getTime() <= Date.now()) {
      setError('The due date must be in the future.')
      return
    }
    setIsLoading(true)
    setError('')
    const failure = await onAdd({
      title,
      description: description || undefined,
      item_type: itemType,
      due_date: dueDate ? fromLocalInput(dueDate) : undefined,
    })
    if (failure) {
      setError(failure)
      setIsLoading(false)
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
            onChange={(e) => setTitle(e.target.value)}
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
            onChange={(e) => setDescription(e.target.value)}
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
            onChange={(e) => setItemType(e.target.value as ItemType)}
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
        hint="Your local time. A saved task cannot be edited or removed."
      >
        {(props) => (
          <input
            {...props}
            type="datetime-local"
            required={itemType === 'LAB_TEST'}
            max={MAX_LOCAL_INPUT}
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
            className="input-base"
          />
        )}
      </Field>

      <div className="flex gap-2">
        <Button type="submit" isLoading={isLoading} className="flex-1">
          Add Task
        </Button>
        <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
