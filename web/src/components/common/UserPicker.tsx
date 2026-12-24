import { useCallback, useState } from 'react'
import { api } from '../../api/client'
import { useResource } from '../../hooks/useResource'
import type { UserSummary } from '../../types'
import { Field } from './Field'

// A user already chosen may be known only by id and email.
export type PickedUser = Pick<UserSummary, 'id' | 'email'> & Partial<UserSummary>

interface UserPickerProps {
  label: string
  value: PickedUser | null
  onChange: (user: PickedUser | null) => void
  excludeId?: string
}

export const UserPicker: React.FC<UserPickerProps> = ({ label, value, onChange, excludeId }) => {
  const [query, setQuery] = useState('')
  const load = useCallback(() => api.listUsers({ q: query || undefined, limit: 100 }), [query])
  const { data, error } = useResource(load)

  const found = (data?.items ?? []).filter((user) => user.id !== excludeId)
  // Keep the current choice listed even when the search no longer matches it.
  const options: PickedUser[] = value && !found.some((u) => u.id === value.id) ? [value, ...found] : found

  return (
    <div className="space-y-2">
      <Field label={`Search ${label.toLowerCase()} by email`}>
        {(props) => (
          <input
            {...props}
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            // Enter would submit the surrounding form.
            onKeyDown={(e) => {
              if (e.key === 'Enter') e.preventDefault()
            }}
            className="input-base"
            autoComplete="off"
          />
        )}
      </Field>
      <Field
        label={`${label} *`}
        hint={
          error ||
          (data && data.total > data.items.length
            ? `Showing ${data.items.length} of ${data.total} users. Search to narrow the list.`
            : undefined)
        }
      >
        {(props) => (
          <select
            {...props}
            value={value?.id ?? ''}
            onChange={(e) => onChange(options.find((u) => u.id === e.target.value) ?? null)}
            className="input-base"
            required
          >
            <option value="">Select a user</option>
            {options.map((user) => (
              <option key={user.id} value={user.id}>
                {user.email}
                {user.role && ` (${user.role})`}
              </option>
            ))}
          </select>
        )}
      </Field>
    </div>
  )
}
