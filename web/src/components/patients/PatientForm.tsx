import React, { useState } from 'react'
import { api } from '../../api/client'
import { errorMessage } from '../../api/errors'
import { useToast } from '../../hooks/useToast'
import { useBlockClose } from '../../hooks/useBlockClose'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

interface PatientFormProps {
  onSuccess: () => void
  onCancel: () => void
}

export const PatientForm: React.FC<PatientFormProps> = ({ onSuccess, onCancel }) => {
  const [mrn, setMrn] = useState('')
  const [name, setName] = useState('')
  const [dateOfBirth, setDateOfBirth] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  useBlockClose(isLoading)
  const { addToast } = useToast()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)
    setError('')

    try {
      await api.createPatient({ mrn, name, date_of_birth: dateOfBirth || undefined })
      addToast('Patient created successfully', 'success')
      onSuccess()
    } catch (err) {
      setError(errorMessage(err))
      setIsLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <ErrorMessage message={error} />

      <Field label="MRN (Medical Record Number) *">
        {(props) => (
          <input
            {...props}
            type="text"
            value={mrn}
            onChange={(e) => setMrn(e.target.value)}
            className="input-base"
            required
          />
        )}
      </Field>

      <Field label="Full Name *">
        {(props) => (
          <input
            {...props}
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="input-base"
            required
          />
        )}
      </Field>

      <Field label="Date of Birth">
        {(props) => (
          <input
            {...props}
            type="date"
            value={dateOfBirth}
            onChange={(e) => setDateOfBirth(e.target.value)}
            className="input-base"
          />
        )}
      </Field>

      <div className="flex gap-2">
        <Button type="submit" isLoading={isLoading} className="flex-1">
          Create Patient
        </Button>
        <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
