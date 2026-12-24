import assert from 'node:assert/strict'
import { test } from 'node:test'
import { itemChanges, itemForm } from '../src/utils/items.ts'
import { toLocalInput } from '../src/utils/format.ts'

process.env.TZ = 'Asia/Kolkata'
const now = Date.parse('2026-12-24T12:00:00Z')
const overdue = {
  title: 'Repeat CRP',
  description: 'Fasting',
  item_type: 'LAB_TEST' as const,
  due_date: '2026-12-20T05:11:42Z',
}

test('only what was changed is sent, so an untouched past date is not', () => {
  const form = { ...itemForm(overdue), title: 'Repeat CRP and FBC' }
  assert.deepEqual(itemChanges(overdue, form, now), { changes: { title: 'Repeat CRP and FBC' } })
})

test('nothing changed, nothing sent', () => {
  assert.deepEqual(itemChanges(overdue, itemForm(overdue), now), { changes: {} })
})

test('an overdue date can be moved forward', () => {
  const form = { ...itemForm(overdue), due_date: toLocalInput('2026-12-25T05:11:00Z') }
  assert.deepEqual(itemChanges(overdue, form, now), {
    changes: { due_date: '2026-12-25T05:11:00.000Z' },
  })
})

test('a description can be emptied', () => {
  const form = { ...itemForm(overdue), description: '' }
  assert.deepEqual(itemChanges(overdue, form, now), { changes: { description: '' } })
})

test('a new date in the past, or a removed date, is refused', () => {
  const past = { ...itemForm(overdue), due_date: '2026-12-23T10:00' }
  assert.match(itemChanges(overdue, past, now).error!, /future/)
  const none = { ...itemForm(overdue), due_date: '' }
  assert.match(itemChanges(overdue, none, now).error!, /not removed/)
})

test('a lab test needs a due date', () => {
  const task = { ...overdue, item_type: 'FOLLOW_UP' as const, due_date: null }
  const form = { ...itemForm(task), item_type: 'LAB_TEST' as const }
  assert.match(itemChanges(task, form, now).error!, /lab test/i)
})
