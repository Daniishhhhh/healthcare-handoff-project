import React, { useEffect, useRef } from 'react'

interface ErrorMessageProps {
  message: string
  /** For a failed background load: announce it, but leave focus where it is. */
  quiet?: boolean
}

/** A new error takes focus and is scrolled into view: it may be far from the button. */
export const ErrorMessage: React.FC<ErrorMessageProps> = ({ message, quiet = false }) => {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!message || quiet) return
    const show = () => {
      ref.current?.focus({ preventScroll: true })
      // Centred, so that the sticky navigation does not cover it.
      ref.current?.scrollIntoView({ block: 'center' })
    }
    show()
    // Submitting again with the same mistake leaves the message unchanged.
    const form = ref.current?.closest('form')
    const again = () => setTimeout(show)
    form?.addEventListener('submit', again)
    return () => form?.removeEventListener('submit', again)
  }, [message, quiet])

  return message ? (
    <div
      ref={ref}
      tabIndex={-1}
      role="alert"
      className="whitespace-pre-line rounded-lg border border-red-300 bg-red-50 p-3 text-sm text-red-800"
    >
      <strong>Error: </strong>
      {message}
    </div>
  ) : null
}
