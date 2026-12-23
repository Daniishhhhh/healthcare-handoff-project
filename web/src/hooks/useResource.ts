import { useCallback, useEffect, useRef, useState } from 'react'
import { errorMessage } from '../api/errors'

interface State<T> {
  data: T | null
  error: string
  // The loader that produced this state, to tell when newer data is on the way.
  source: (() => Promise<T>) | null
}

/**
 * Load data and reload it on demand. `load` must be stable (useCallback): a new
 * function means a new request. Late answers to older requests are ignored.
 */
export function useResource<T>(load: () => Promise<T>) {
  const [state, setState] = useState<State<T>>({ data: null, error: '', source: null })
  const latest = useRef(0)

  const reload = useCallback(() => {
    const request = ++latest.current
    return load().then(
      (data) => {
        if (request === latest.current) setState({ data, error: '', source: load })
      },
      (error: unknown) => {
        if (request === latest.current) {
          setState((prev) => ({ data: prev.data, error: errorMessage(error), source: load }))
        }
      },
    )
  }, [load])

  useEffect(() => {
    void reload()
  }, [reload])

  return { data: state.data, error: state.error, isLoading: state.source !== load, reload }
}
