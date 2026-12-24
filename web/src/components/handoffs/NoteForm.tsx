import React, { useState } from 'react'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

interface NoteFormProps {
  label: string
  submitLabel: string
  variant?: 'primary' | 'secondary' | 'danger'
  minLength?: number
  maxLength?: number
  hint?: string
  disabled?: boolean
  /** Resolves to the error to show, or '' on success. */
  onSubmit: (text: string) => Promise<string>
}

/** One required piece of text and a button, shown in place. */
export const NoteForm: React.FC<NoteFormProps> = ({
  label,
  submitLabel,
  variant = 'primary',
  minLength = 1,
  maxLength = 1000,
  hint,
  disabled,
  onSubmit,
}) => {
  const [text, setText] = useState('')
  const [error, setError] = useState('')

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    const value = text.trim()
    if (value.length < minLength) {
      setError(
        minLength > 1 ? `Write at least ${minLength} characters.` : 'This field is required.',
      )
      return
    }
    setError('')
    const failure = await onSubmit(value)
    if (failure) setError(failure)
    else setText('')
  }

  return (
    <form onSubmit={submit} className="space-y-2" noValidate>
      <Field label={`${label} *`} hint={hint}>
        {(props) => (
          <textarea
            {...props}
            className="input-base"
            rows={2}
            required
            maxLength={maxLength}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
        )}
      </Field>
      <ErrorMessage message={error} />
      <Button type="submit" variant={variant} disabled={disabled}>
        {submitLabel}
      </Button>
    </form>
  )
}
