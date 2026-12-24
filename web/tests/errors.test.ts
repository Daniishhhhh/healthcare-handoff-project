import assert from 'node:assert/strict'
import { test } from 'node:test'
import { errorMessage } from '../src/api/errors.ts'

const refused = (error: string, message: string, item_ids: string[]) => ({
  isAxiosError: true,
  response: { status: 409, data: { error, message, details: { item_ids } } },
})

const items = [
  { id: 'a', title: 'Repeat CRP' },
  { id: 'b', title: 'Call family' },
]

test('open tasks are named when completing is refused', () => {
  assert.equal(
    errorMessage(refused('OPEN_ITEMS', 'Some tasks are not completed.', ['a', 'b']), items),
    'Some tasks are not completed.\nTask "Repeat CRP"\nTask "Call family"',
  )
})

test('a task that is not loaded is not shown as an id', () => {
  assert.equal(
    errorMessage(refused('UNDECIDED_TASKS', 'Decide first.', ['zz']), items),
    'Decide first.\nA task not shown here',
  )
})
