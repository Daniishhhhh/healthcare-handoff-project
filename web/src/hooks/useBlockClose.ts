import { createContext, useContext, useEffect } from 'react'

export const BlockCloseContext = createContext<(blocked: boolean) => void>(() => {})

/**
 * Keep the surrounding dialog open while a request is running, so that its
 * answer, including an error, still has somewhere to be shown.
 */
export function useBlockClose(blocked: boolean) {
  const setBlocked = useContext(BlockCloseContext)
  useEffect(() => {
    setBlocked(blocked)
    return () => setBlocked(false)
  }, [blocked, setBlocked])
}
