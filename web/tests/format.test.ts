// Times must read exactly as the receiver check writes them, in the browser's zone.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { browserTimeZone, formatDate, formatDateTime } from '../src/utils/format.ts'

const at = (zone: string, iso: string) => {
  process.env.TZ = zone
  return formatDateTime(iso)
}

test('a zone ahead of UTC is named by its offset', () => {
  assert.equal(at('Asia/Kolkata', '2026-12-25T05:11:00Z'), '25 Dec 2026, 10:41 UTC+05:30')
})

test('UTC alone when the offset is zero', () => {
  assert.equal(at('UTC', '2026-12-25T05:11:00Z'), '25 Dec 2026, 05:11 UTC')
  assert.equal(at('Europe/London', '2026-01-05T00:07:00Z'), '5 Jan 2026, 00:07 UTC')
})

test('the offset is that of the date shown, not of today', () => {
  assert.equal(at('Europe/London', '2026-09-03T23:30:00Z'), '4 Sep 2026, 00:30 UTC+01:00')
})

test('a zone behind UTC', () => {
  assert.equal(at('America/St_Johns', '2026-01-01T02:00:00Z'), '31 Dec 2025, 22:30 UTC-03:30')
})

test('dates alone are written the same way', () => {
  process.env.TZ = 'Asia/Kolkata'
  assert.equal(formatDate('2026-12-24T20:00:00Z'), '25 Dec 2026')
  assert.equal(formatDate(null), '-')
  assert.equal(formatDateTime(null), '-')
})

test('the zone sent with a check is an IANA name', () => {
  assert.match(browserTimeZone(), /^[A-Za-z_]+(\/[A-Za-z0-9_+-]+)*$/)
})
