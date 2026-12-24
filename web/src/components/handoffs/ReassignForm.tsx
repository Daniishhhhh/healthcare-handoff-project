import React, { useRef, useState } from 'react'
import { Button } from '../common/Button'
import { UserPicker, type PickedUser } from '../common/UserPicker'
import { NoteForm } from './NoteForm'

interface ReassignFormProps {
  /** The button that opens the form. */
  label: string
  disabled: boolean
  onSubmit: (to: string, reason: string) => Promise<string>
}

/** Admin only: pick a new person and say why. */
export const ReassignForm: React.FC<ReassignFormProps> = ({ label, disabled, onSubmit }) => {
  const [open, setOpen] = useState(false)
  const [user, setUser] = useState<PickedUser | null>(null)

  const place = useRef<HTMLDivElement>(null)

  return (
    <div ref={place} className="space-y-2">
      <Button variant="secondary" size="sm" aria-expanded={open} onClick={() => setOpen(!open)}>
        {label}
      </Button>
      {open && (
        <div className="space-y-2 rounded-lg border border-gray-300 p-3">
          <UserPicker label="New person" value={user} onChange={setUser} />
          <NoteForm
            label="Reason for reassigning"
            submitLabel="Reassign"
            maxLength={255}
            disabled={disabled}
            onSubmit={async (reason) => {
              if (!user) return 'Choose a person first.'
              const failure = await onSubmit(user.id, reason)
              if (!failure) {
                // The focused button is about to close: go back to the one that opened it.
                place.current?.querySelector('button')?.focus()
                setOpen(false)
              }
              return failure
            }}
          />
        </div>
      )}
    </div>
  )
}
