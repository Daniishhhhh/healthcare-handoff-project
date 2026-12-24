// Correcting a task of a draft: what the form holds, and what is sent.
import type { CreateItemRequest, HandoffItem, ItemType } from '../types'
import {
  fromLocalInput,
  INVALID_DATE_MESSAGE,
  isValidLocalInput,
  toLocalInput,
} from './format.ts'

export interface ItemValues {
  title: string
  description: string
  item_type: ItemType
  /** As a datetime-local input holds it. */
  due_date: string
}

type Saved = Pick<HandoffItem, 'title' | 'description' | 'item_type' | 'due_date'>

export const itemForm = (item?: Saved): ItemValues => ({
  title: item?.title ?? '',
  description: item?.description ?? '',
  item_type: item?.item_type ?? 'FOLLOW_UP',
  due_date: toLocalInput(item?.due_date ?? null),
})

/** Why the form cannot be saved, or '' if it can. `before` is the task being corrected. */
function problem(values: ItemValues, before: ItemValues | null, now: number) {
  const { due_date: due, item_type: type } = values
  // An untouched date is not sent, so it is not checked either.
  const moved = !before || due !== before.due_date
  if (moved && due && !isValidLocalInput(due)) return `Due Date: ${INVALID_DATE_MESSAGE}`
  if (moved && !due && before?.due_date) return 'A due date can be changed but not removed.'
  if (type === 'LAB_TEST' && !due) return 'A lab test needs a due date.'
  if (moved && due && new Date(due).getTime() <= now) return 'The due date must be in the future.'
  return ''
}

export const newItemProblem = (values: ItemValues, now: number) => problem(values, null, now)

export function itemChanges(
  item: Saved,
  values: ItemValues,
  now: number,
): { changes?: Partial<CreateItemRequest>; error?: string } {
  const before = itemForm(item)
  const error = problem(values, before, now)
  if (error) return { error }
  const changes: Partial<CreateItemRequest> = {}
  if (values.title !== before.title) changes.title = values.title
  if (values.description !== before.description) changes.description = values.description
  if (values.item_type !== before.item_type) changes.item_type = values.item_type
  if (values.due_date !== before.due_date) changes.due_date = fromLocalInput(values.due_date)
  return { changes }
}
