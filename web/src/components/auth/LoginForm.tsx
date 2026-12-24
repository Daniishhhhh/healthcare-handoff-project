import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../api/client'
import { errorMessage } from '../../api/errors'
import { useAuth } from '../../hooks/useAuth'
import { useToast } from '../../hooks/useToast'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

export const LoginForm: React.FC = () => {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const { login } = useAuth()
  const { addToast } = useToast()
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)
    setError('')

    try {
      const response = await api.login({ email, password })
      login(response.access_token, response.user)
      addToast('Login successful!', 'success')
      navigate('/')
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
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="input-base"
            autoComplete="username"
            required
          />
        )}
      </Field>

      <Field label="Password">
        {(props) => (
          <input
            {...props}
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="input-base"
            autoComplete="current-password"
            required
          />
        )}
      </Field>

      <Button type="submit" isLoading={isLoading} className="w-full">
        Login
      </Button>
    </form>
  )
}
