import type {
  AllergyStatus,
  HandoffStatus,
  ItemStatus,
  ItemType,
  Priority,
  Severity,
} from '../types'

// Every status is written out, so colour is never the only cue.
export const STATUS_LABELS: Record<HandoffStatus, string> = {
  DRAFT: 'Draft',
  PENDING_REVIEW: 'Pending review',
  ACCEPTED: 'Accepted',
  COMPLETED: 'Completed',
  ESCALATED: 'Escalated',
}

export const STATUS_BADGES: Record<HandoffStatus, string> = {
  DRAFT: 'badge-info',
  PENDING_REVIEW: 'badge-warning',
  ACCEPTED: 'badge-success',
  COMPLETED: 'badge-success',
  ESCALATED: 'badge-error',
}

export const PRIORITY_LABELS: Record<Priority, string> = {
  LOW: 'Low',
  MEDIUM: 'Medium',
  HIGH: 'High',
  CRITICAL: 'Critical',
}

export const ITEM_TYPE_LABELS: Record<ItemType, string> = {
  LAB_TEST: 'Lab test',
  MEDICATION: 'Medication',
  FOLLOW_UP: 'Follow-up',
  MONITORING: 'Monitoring',
  CONSULTATION: 'Consultation',
  OTHER: 'Other',
}

export const ITEM_STATUS_LABELS: Record<ItemStatus, string> = {
  OPEN: 'Open',
  IN_PROGRESS: 'In progress',
  COMPLETED: 'Completed',
}

export const formatDateTime = (value: string | null) =>
  value ? new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '-'

export const formatDate = (value: string | null) =>
  value ? new Date(value).toLocaleDateString() : '-'

/** A server time (UTC) as the local value a datetime-local input expects. */
export function toLocalInput(value: string | null): string {
  if (!value) return ''
  const date = new Date(value)
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

/** A datetime-local value (local time) as the UTC time the server stores. */
export const fromLocalInput = (value: string) => new Date(value).toISOString()

/** Inputs accept 5- and 6-digit years unless given a maximum. */
export const MAX_LOCAL_INPUT = '9999-12-31T23:59'

export const INVALID_DATE_MESSAGE = 'Enter a valid date and time, with a four-digit year.'

export const isValidLocalInput = (value: string) =>
  value <= MAX_LOCAL_INPUT && !Number.isNaN(new Date(value).getTime())

export const SEVERITY_LABELS: Record<Severity, string> = {
  STABLE: 'Stable',
  WATCHER: 'Watcher',
  UNSTABLE: 'Unstable',
}

export const ALLERGY_STATUS_LABELS: Record<AllergyStatus, string> = {
  UNKNOWN: 'Unknown (not yet established)',
  NONE_KNOWN: 'No known allergies',
  HAS_ALLERGIES: 'Has allergies (list them below)',
}
