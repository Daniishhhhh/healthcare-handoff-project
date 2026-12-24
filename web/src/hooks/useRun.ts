import { useEffect, useRef, useState } from 'react'
import { CONFLICT_MESSAGE, errorMessage, isVersionConflict } from '../api/errors'
import { rememberFocus } from '../utils/focus'
import { useToast } from './useToast'

/**
 * Run one write at a time, then reload so the next one has the new version.
 * `run` resolves to the error message, or '' on success. `explain` words an error.
 */
export function useRun(
  reload: () => Promise<unknown>,
  explain: (error: unknown) => string | Promise<string> = errorMessage,
) {
  const { addToast } = useToast()
  const [busy, setBusy] = useState('')
  const running = useRef(false)
  const restore = useRef<(() => void) | null>(null)
  const [done, setDone] = useState(0)

  // After the redraw that follows an action, when buttons are enabled again.
  useEffect(() => {
    restore.current?.()
    restore.current = null
  }, [done])

  const run = async (name: string, request: () => Promise<unknown>, success: string) => {
    if (running.current) return 'Another action is still running.'
    running.current = true
    restore.current = rememberFocus()
    setBusy(name)
    let failure = ''
    try {
      await request()
      addToast(success, 'success')
    } catch (err) {
      failure = isVersionConflict(err) ? CONFLICT_MESSAGE : await explain(err)
    }
    await reload()
    running.current = false
    setBusy('')
    setDone((n) => n + 1)
    return failure
  }

  return { run, busy }
}
