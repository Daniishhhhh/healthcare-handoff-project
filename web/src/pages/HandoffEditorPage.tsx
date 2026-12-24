import React, { useCallback } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Layout } from '../components/common/Layout'
import { HandoffEditor } from '../components/handoffs/HandoffEditor'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { useToast } from '../hooks/useToast'

export const HandoffEditorPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { addToast } = useToast()

  const saved = (handoffId: string) => {
    addToast('Draft saved', 'success')
    navigate(`/handoffs/${handoffId}`)
  }

  return (
    <Layout>
      <h1 className="mb-6 text-2xl font-bold">{id ? 'Edit draft' : 'New handoff'}</h1>
      {id ? (
        <ExistingDraft key={id} id={id} onSaved={saved} />
      ) : (
        <HandoffEditor onSaved={saved} onCancel={() => navigate('/handoffs')} />
      )}
    </Layout>
  )
}

const ExistingDraft: React.FC<{ id: string; onSaved: (id: string) => void }> = ({
  id,
  onSaved,
}) => {
  const { user } = useAuth()
  const navigate = useNavigate()
  const load = useCallback(() => api.getHandoff(id), [id])
  const { data, error, isLoading } = useResource(load)

  if (isLoading) return <p>Loading...</p>
  if (!data) return <ErrorMessage message={error} />
  if (data.status !== 'DRAFT' || data.created_by !== user?.id) {
    return (
      <p>
        Only the sender can edit a draft.{' '}
        <Link to={`/handoffs/${id}`} className="text-blue-700 underline">
          Back to the handoff
        </Link>
      </p>
    )
  }
  return (
    <HandoffEditor
      draft={data}
      onSaved={onSaved}
      onCancel={() => navigate(`/handoffs/${id}`)}
    />
  )
}
