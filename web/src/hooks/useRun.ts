import { useRef, useState } from 'react'
import { CONFLICT_MESSAGE, errorMessage, isVersionConflict } from '../api/errors'
import { useToast } from './useToast'

/**
 * Run one write at a time, then reload so the next one has the new version.
 * `run` resolves to the error message, or '' on success.
 */
export function useRun(reload: () => Promise<unknown>) {
  const { addToast } = useToast()
  const [busy, setBusy] = useState('')
  const running = useRef(false)

  const run = async (name: string, request: () => Promise<unknown>, success: string) => {
    if (running.current) return 'Another action is still running.'
    running.current = true
    setBusy(name)
    let failure = ''
    try {
      await request()
      addToast(success, 'success')
    } catch (err) {
      failure = isVersionConflict(err) ? CONFLICT_MESSAGE : errorMessage(err)
    }
    await reload()
    running.current = false
    setBusy('')
    return failure
  }

  return { run, busy }
}
