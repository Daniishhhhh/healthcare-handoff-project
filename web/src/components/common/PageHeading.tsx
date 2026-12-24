import React, { useEffect, useRef } from 'react'
import { useLocation } from 'react-router-dom'

/** A page's h1. It takes focus when the page was reached from within the app. */
export const PageHeading: React.FC<{ className: string; children: React.ReactNode }> = ({
  className,
  children,
}) => {
  const ref = useRef<HTMLHeadingElement>(null)
  // "default" is the first page loaded, where focus belongs at the top.
  const arrived = useLocation().key !== 'default'

  useEffect(() => {
    const focused = document.activeElement
    if (!arrived || focused?.closest('main, dialog')) return
    window.scrollTo(0, 0)
    ref.current?.focus({ preventScroll: true })
    // Only on appearing: a later change of address does not move focus.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <h1 ref={ref} tabIndex={-1} className={className}>
      {children}
    </h1>
  )
}
