import { useRef } from 'react'
import { Button } from './Button'

interface PagerProps {
  total: number
  limit: number
  offset: number
  onChange: (offset: number) => void
}

export const Pager: React.FC<PagerProps> = ({ total, limit, offset, onChange }) => {
  const nav = useRef<HTMLElement>(null)
  const go = (next: number) => {
    // The pressed button is about to be switched off, which would drop the keyboard's place.
    const atTheEnd = next < offset ? next === 0 : next + limit >= total
    if (atTheEnd) nav.current?.focus({ preventScroll: true })
    onChange(next)
  }

  if (total <= limit && offset === 0) return null
  return (
    <nav ref={nav} tabIndex={-1} aria-label="Pages" className="mt-6 flex items-center justify-center gap-4">
      <Button
        variant="secondary"
        size="sm"
        disabled={offset === 0}
        onClick={() => go(Math.max(0, offset - limit))}
      >
        Previous
      </Button>
      <span className="text-sm text-gray-700">
        {Math.min(offset + 1, total)}-{Math.min(offset + limit, total)} of {total}
      </span>
      <Button
        variant="secondary"
        size="sm"
        disabled={offset + limit >= total}
        onClick={() => go(offset + limit)}
      >
        Next
      </Button>
    </nav>
  )
}
