import React, { useCallback } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { PageHeading } from '../components/common/PageHeading'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Layout } from '../components/common/Layout'
import { HandoffEditor } from '../components/handoffs/HandoffEditor'
import { HandoffNotices } from '../components/handoffs/HandoffNotices'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { useToast } from '../hooks/useToast'
import { canCreateRecords } from '../utils/permissions'

export const HandoffEditorPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { addToast } = useToast()
  const { user } = useAuth()
  // Reached by address: the server refuses other roles, so do not offer the form.
  const refused = !id && !canCreateRecords(user!)

  const saved = (handoffId: string) => {
    addToast('Draft saved', 'success')
    navigate(`/handoffs/${handoffId}`)
  }

  return (
    <Layout>
      <PageHeading className="mb-6 text-2xl font-bold">{id ? 'Edit draft' : 'New handoff'}</PageHeading>
      {id ? (
        <ExistingDraft key={id} id={id} onSaved={saved} />
      ) : refused ? (
        <p>
          Only doctors and admins can start a handoff.{' '}
          <Link to="/handoffs" className="text-blue-700 underline">
            Back to handoffs
          </Link>
        </p>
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
    <div className="space-y-4">
      {/* The reason for a return is wanted while correcting the draft. */}
      <HandoffNotices handoff={data} />
      <HandoffEditor
        draft={data}
        onSaved={onSaved}
        onCancel={() => navigate(`/handoffs/${id}`)}
      />
    </div>
  )
}
