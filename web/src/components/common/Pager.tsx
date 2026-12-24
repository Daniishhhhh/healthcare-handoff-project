import { Button } from './Button'

interface PagerProps {
  total: number
  limit: number
  offset: number
  onChange: (offset: number) => void
}

export const Pager: React.FC<PagerProps> = ({ total, limit, offset, onChange }) => {
  if (total <= limit && offset === 0) return null
  return (
    <nav aria-label="Pages" className="mt-6 flex items-center justify-center gap-4">
      <Button
        variant="secondary"
        size="sm"
        disabled={offset === 0}
        onClick={() => onChange(Math.max(0, offset - limit))}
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
        onClick={() => onChange(offset + limit)}
      >
        Next
      </Button>
    </nav>
  )
}
