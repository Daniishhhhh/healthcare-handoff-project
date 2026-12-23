import React, { useState } from 'react'
import { useBlockClose } from '../../hooks/useBlockClose'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

interface ReasonFormProps {
  label: string
  submitLabel: string
  variant: 'danger' | 'primary'
  /** Resolves to the error to show, or '' on success. */
  onSubmit: (text: string) => Promise<string>
  onCancel: () => void
}

export const ReasonForm: React.FC<ReasonFormProps> = ({
  label,
  submitLabel,
  variant,
  onSubmit,
  onCancel,
}) => {
  const [text, setText] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  useBlockClose(isLoading)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!text.trim()) {
      setError(`${label} is required.`)
      return
    }
    setIsLoading(true)
    setError('')
    const failure = await onSubmit(text.trim())
    if (failure) {
      setError(failure)
      setIsLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <ErrorMessage message={error} />
      <Field label={`${label} *`}>
        {(props) => (
          <textarea
            {...props}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="input-base"
            rows={4}
            maxLength={1000}
            required
          />
        )}
      </Field>
      <div className="flex gap-2">
        <Button type="submit" variant={variant} isLoading={isLoading} className="flex-1">
          {submitLabel}
        </Button>
        <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
