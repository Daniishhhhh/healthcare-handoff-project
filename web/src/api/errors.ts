import { isAxiosError } from 'axios'

interface ErrorBody {
  error?: string
  message?: string
  details?: Record<string, unknown>
  detail?: unknown
}

export const CONFLICT_MESSAGE =
  'Someone else changed this handoff. It has been reloaded: check it, then try again.'

function describe(value: unknown): string {
  if (typeof value === 'string') return value
  if (value && typeof value === 'object') {
    const entry = value as { message?: unknown; msg?: unknown }
    if (typeof entry.message === 'string') return entry.message
    if (typeof entry.msg === 'string') return entry.msg
  }
  return JSON.stringify(value)
}

/** The server's own explanation of a failed request, one point per line. */
export function errorMessage(error: unknown): string {
  if (!isAxiosError<ErrorBody>(error)) return 'Something went wrong.'
  if (!error.response) return 'Cannot reach the server.'

  const body = error.response.data
  const lines: string[] = []
  if (body?.message) lines.push(body.message)

  const failures = body?.details?.failures
  if (Array.isArray(failures)) {
    lines.push(...failures.map(describe))
  } else if (body?.details && error.response.status === 422) {
    lines.push(...Object.entries(body.details).map(([field, why]) => `${field}: ${describe(why)}`))
  }

  // FastAPI's default shape.
  if (Array.isArray(body?.detail)) lines.push(...body.detail.map(describe))
  else if (body?.detail) lines.push(describe(body.detail))

  return lines.join('\n') || `Request failed (${error.response.status}).`
}

export function isVersionConflict(error: unknown): boolean {
  return (
    isAxiosError<ErrorBody>(error) &&
    error.response?.status === 409 &&
    error.response.data?.error === 'VERSION_CONFLICT'
  )
}
