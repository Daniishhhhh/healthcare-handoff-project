import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../api/client'
import { errorMessage } from '../../api/errors'
import { useToast } from '../../hooks/useToast'
import type { SignupRequest } from '../../types'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

// At least 12 characters with an uppercase letter, a digit and a special character.
const PASSWORD_PATTERN = '(?=.*[A-Z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).{12,}'
const PASSWORD_RULE =
  'At least 12 characters, with 1 uppercase letter, 1 digit and 1 special character.'

export const SignupForm: React.FC = () => {
  const [formData, setFormData] = useState<SignupRequest>({
    email: '',
    password: '',
    role: 'intern',
  })
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const { addToast } = useToast()
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)
    setError('')

    try {
      await api.signup(formData)
      addToast('Signup successful! Please login.', 'success')
      navigate('/login')
    } catch (err) {
      setError(errorMessage(err))
      setIsLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <ErrorMessage message={error} />

      <Field label="Email">
        {(props) => (
          <input
            {...props}
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            className="input-base"
            autoComplete="username"
            required
          />
        )}
      </Field>

      <Field label="Password" hint={PASSWORD_RULE}>
        {(props) => (
          <input
            {...props}
            type="password"
            value={formData.password}
            onChange={(e) => setFormData({ ...formData, password: e.target.value })}
            className="input-base"
            autoComplete="new-password"
            minLength={12}
            pattern={PASSWORD_PATTERN}
            title={PASSWORD_RULE}
            required
          />
        )}
      </Field>

      <Field label="Role" hint="Doctor and admin roles are granted by an administrator.">
        {(props) => (
          <select
            {...props}
            value={formData.role}
            onChange={(e) =>
              setFormData({ ...formData, role: e.target.value as SignupRequest['role'] })
            }
            className="input-base"
          >
            <option value="intern">Intern</option>
            <option value="nurse">Nurse</option>
          </select>
        )}
      </Field>

      <Button type="submit" isLoading={isLoading} className="w-full">
        Sign Up
      </Button>
    </form>
  )
}
