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

/**
 * The server's own explanation of a failed request, one point per line.
 * Tasks it names by id are written by title, taken from `items`.
 */
export function errorMessage(error: unknown, items: { id: string; title: string }[] = []): string {
  if (!isAxiosError<ErrorBody>(error)) return 'Something went wrong.'
  if (!error.response) return 'Cannot reach the server.'

  const body = error.response.data
  const lines: string[] = []
  if (body?.message) lines.push(body.message)

  const findings = body?.details?.blocks ?? body?.details?.warnings
  if (Array.isArray(findings)) {
    lines.push(...findings.map(describe))
  } else if (body?.details && error.response.status === 422) {
    lines.push(...Object.entries(body.details).map(([field, why]) => `${field}: ${describe(why)}`))
  }

  const tasks = body?.details?.item_ids
  if (Array.isArray(tasks)) {
    lines.push(
      ...tasks.map((id) => {
        const item = items.find((i) => i.id === id)
        return item ? `Task "${item.title}"` : 'A task not shown here'
      }),
    )
  }

  // FastAPI's default shape.
  if (Array.isArray(body?.detail)) lines.push(...body.detail.map(describe))
  else if (body?.detail) lines.push(describe(body.detail))

  return lines.join('\n') || `Request failed (${error.response.status}).`
}

/** The server's name for what was refused, else null. */
export function errorCode(error: unknown): string | null {
  return isAxiosError<ErrorBody>(error) ? (error.response?.data?.error ?? null) : null
}

/** The open check named by a 423 CHECK_IN_PROGRESS answer, else null. */
export function lockedCheckId(error: unknown): string | null {
  if (!isAxiosError<ErrorBody>(error) || error.response?.status !== 423) return null
  const id = error.response.data?.details?.check_id
  return typeof id === 'string' ? id : null
}

export function isVersionConflict(error: unknown): boolean {
  return (
    isAxiosError<ErrorBody>(error) &&
    error.response?.status === 409 &&
    error.response.data?.error === 'VERSION_CONFLICT'
  )
}
