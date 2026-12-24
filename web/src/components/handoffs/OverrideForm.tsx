import React from 'react'
import { NoteForm } from './NoteForm'

interface OverrideFormProps {
  disabled: boolean
  /** Resolves to the error to show, or '' on success. */
  onSubmit: (reason: string) => Promise<string>
}

/** Always shown to the receiver: acceptance without the check, on the record. */
export const OverrideForm: React.FC<OverrideFormProps> = ({ disabled, onSubmit }) => (
  <section
    aria-labelledby="override-title"
    className="space-y-3 rounded-lg border-2 border-red-300 bg-white p-6"
  >
    <h2 id="override-title" className="text-lg font-bold">
      Emergency override
    </h2>
    <p>
      Accept now without the check and without deciding every task. This is recorded, with your
      reason, and shown to the sender. Undecided tasks stay with the sender.
    </p>
    <NoteForm
      label="Reason for the override"
      hint="At least 10 characters."
      submitLabel="Override and accept"
      variant="danger"
      minLength={10}
      maxLength={255}
      disabled={disabled}
      onSubmit={onSubmit}
    />
  </section>
)
