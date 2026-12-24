import React, { useCallback, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { api } from '../api/client'
import { CONFLICT_MESSAGE, errorMessage, isVersionConflict } from '../api/errors'
import { Button } from '../components/common/Button'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Modal } from '../components/common/Modal'
import { Navbar } from '../components/common/Navbar'
import { HandoffForm } from '../components/handoffs/HandoffForm'
import { ItemForm } from '../components/handoffs/ItemForm'
import { ItemList } from '../components/handoffs/ItemList'
import { ReadinessModal } from '../components/handoffs/ReadinessModal'
import { ReasonForm } from '../components/handoffs/ReasonForm'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { useToast } from '../hooks/useToast'
import type { Handoff, User } from '../types'
import { formatDateTime, PRIORITY_LABELS, STATUS_BADGES, STATUS_LABELS } from '../utils/format'
import { handoffPermissions } from '../utils/permissions'

type Dialog = 'edit' | 'item' | 'escalate' | 'resolve' | 'readiness' | null

export const HandoffDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuth()
  // A new handoff starts with fresh state.
  return <HandoffDetail key={id} id={id!} user={user!} />
}

const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <>
    <Navbar />
    <main className="max-w-4xl mx-auto px-4 py-8">
      <Link to="/handoffs" className="inline-flex items-center gap-2 text-blue-600 mb-6">
        <ArrowLeft size={20} aria-hidden="true" /> Back to Handoffs
      </Link>
      {children}
    </main>
  </>
)

const HandoffDetail: React.FC<{ id: string; user: User }> = ({ id, user }) => {
  const loadHandoff = useCallback(() => api.getHandoff(id), [id])
  const loadItems = useCallback(() => api.listItems(id), [id])
  const handoffResource = useResource(loadHandoff)
  const itemsResource = useResource(loadItems)
  const { addToast } = useToast()
  const [dialog, setDialog] = useState<Dialog>(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const running = useRef(false)

  const reload = () => Promise.all([handoffResource.reload(), itemsResource.reload()])

  /**
   * Run one write at a time, then reload so the next one has the new version.
   * Resolves to the error message, or '' on success.
   */
  const run = async (name: string, request: () => Promise<unknown>, success: string) => {
    if (running.current) return 'Another action is still running.'
    running.current = true
    setBusy(name)
    setError('')
    let failure = ''
    try {
      await request()
      addToast(success, 'success')
    } catch (err) {
      failure = isVersionConflict(err) ? CONFLICT_MESSAGE : errorMessage(err)
    }
    await reload()
    running.current = false
    setBusy('')
    return failure
  }

  /** Reload after a change made elsewhere; no writes until the new version is here. */
  const refresh = async () => {
    running.current = true
    setBusy('reload')
    await reload()
    running.current = false
    setBusy('')
  }

  const act = async (name: string, request: () => Promise<unknown>, success: string) =>
    setError(await run(name, request, success))

  const handoff: Handoff | null = handoffResource.data
  if (!handoff) {
    return (
      <Layout>
        {handoffResource.isLoading ? (
          <p className="text-center text-gray-600">Loading...</p>
        ) : (
          <ErrorMessage message={handoffResource.error} />
        )}
      </Layout>
    )
  }

  const can = handoffPermissions(handoff, user)
  const version = handoff.version
  const close = () => setDialog(null)

  /** For forms in a dialog: close it on success, otherwise hand back the error. */
  const runInDialog = async (name: string, request: () => Promise<unknown>, success: string) => {
    const failure = await run(name, request, success)
    if (!failure) close()
    return failure
  }

  const details = [
    ['Priority', PRIORITY_LABELS[handoff.priority]],
    ['From', handoff.created_by_email ?? 'Unknown'],
    ['To', handoff.assigned_to_email ?? 'Unknown'],
    ['Follow-up due', formatDateTime(handoff.follow_up_deadline)],
    ['Created', formatDateTime(handoff.created_at)],
    ['Accepted', formatDateTime(handoff.accepted_at)],
    ['Completed', formatDateTime(handoff.completed_at)],
  ]

  return (
    <Layout>
      <div className="space-y-4 mb-6">
        <ErrorMessage message={error} />
        <ErrorMessage message={handoffResource.error} />
      </div>

      <div className="bg-white rounded-lg shadow p-6 mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">{handoff.patient_name ?? 'Patient handoff'}</h1>
          <p className="text-sm text-gray-600 mt-1">Handoff {handoff.id}</p>
        </div>
        <p>
          Status: <span className={STATUS_BADGES[handoff.status]}>{STATUS_LABELS[handoff.status]}</span>
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <section className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold mb-4">Diagnosis & Information</h2>
            <p className="text-gray-700 mb-4 whitespace-pre-line">{handoff.diagnosis_summary}</p>
            {[
              ['Pending Tests', handoff.pending_tests],
              ['Medication Changes', handoff.medication_changes],
              ['Additional Notes', handoff.additional_notes],
            ].map(
              ([title, text]) =>
                text && (
                  <div key={title} className="mb-4">
                    <h3 className="font-semibold text-sm mb-2">{title}</h3>
                    <p className="text-gray-600 text-sm whitespace-pre-line">{text}</p>
                  </div>
                ),
            )}
          </section>

          <section className="bg-white rounded-lg shadow p-6">
            <ErrorMessage message={itemsResource.error} />
            {itemsResource.data && (
              <ItemList
                items={itemsResource.data.items}
                canAdd={can.addItem}
                canUpdate={(ownerId) => ownerId === user.id || can.admin}
                disabled={!!busy}
                onAdd={() => setDialog('item')}
                onStatusChange={(item, status) =>
                  act(
                    'item',
                    () => api.updateItemStatus(id, item.id, status, item.version),
                    'Task updated',
                  )
                }
              />
            )}
            {!itemsResource.data && itemsResource.isLoading && <p>Loading tasks...</p>}
          </section>
        </div>

        <div className="space-y-4">
          <section className="bg-white rounded-lg shadow p-6">
            <h2 className="font-bold mb-4">Details</h2>
            <dl className="space-y-3 text-sm">
              {details.map(([term, value]) => (
                <div key={term}>
                  <dt className="text-gray-600">{term}</dt>
                  <dd className="font-semibold break-words">{value}</dd>
                </div>
              ))}
            </dl>
          </section>

          {can.edit && (
            <Button
              variant="secondary"
              className="w-full"
              disabled={!!busy}
              onClick={() => setDialog('edit')}
            >
              Edit Draft
            </Button>
          )}
          {can.edit && (
            <Button
              variant="secondary"
              className="w-full"
              disabled={!!busy}
              onClick={() => setDialog('readiness')}
            >
              Check Readiness
            </Button>
          )}
          {can.edit && (
            <Button
              className="w-full"
              isLoading={busy === 'submit'}
              disabled={!!busy}
              onClick={() =>
                act('submit', () => api.submit(id, [], version), 'Submitted for review')
              }
            >
              Submit for Review
            </Button>
          )}
          {can.review && (
            <Button
              variant="success"
              className="w-full"
              isLoading={busy === 'accept'}
              disabled={!!busy}
              onClick={() => act('accept', () => api.accept(id, version), 'Handoff accepted')}
            >
              Accept Handoff
            </Button>
          )}
          {can.complete && (
            <Button
              variant="success"
              className="w-full"
              isLoading={busy === 'complete'}
              disabled={!!busy}
              onClick={() => act('complete', () => api.complete(id, version), 'Handoff completed')}
            >
              Complete Handoff
            </Button>
          )}
          {can.resolve && (
            <Button className="w-full" disabled={!!busy} onClick={() => setDialog('resolve')}>
              Resolve Escalation
            </Button>
          )}
          {can.escalate && (
            <Button
              variant="danger"
              className="w-full"
              disabled={!!busy}
              onClick={() => setDialog('escalate')}
            >
              Escalate
            </Button>
          )}
        </div>
      </div>

      <Modal isOpen={dialog === 'edit'} onClose={close} title="Edit Draft" size="lg">
        <HandoffForm
          draft={handoff}
          onCancel={close}
          onSaved={() => {
            close()
            setError('')
            addToast('Draft saved', 'success')
            void refresh()
          }}
          onStale={(message) => {
            close()
            setError(message)
            void refresh()
          }}
        />
      </Modal>

      <Modal isOpen={dialog === 'item'} onClose={close} title="Add Task">
        <ItemForm
          onCancel={close}
          onAdd={(item) => runInDialog('item', () => api.addItem(id, item), 'Task added')}
        />
      </Modal>

      <Modal isOpen={dialog === 'escalate'} onClose={close} title="Escalate Handoff">
        <ReasonForm
          label="Reason"
          submitLabel="Escalate"
          variant="danger"
          onCancel={close}
          onSubmit={(reason) =>
            runInDialog('escalate', () => api.escalate(id, reason, version), 'Handoff escalated')
          }
        />
      </Modal>

      <Modal isOpen={dialog === 'resolve'} onClose={close} title="Resolve Escalation">
        <ReasonForm
          label="Action taken"
          submitLabel="Resolve"
          variant="primary"
          onCancel={close}
          onSubmit={(action) =>
            runInDialog(
              'resolve',
              () => api.resolveEscalation(id, action, version),
              'Escalation resolved',
            )
          }
        />
      </Modal>

      {dialog === 'readiness' && (
        <ReadinessModal
          handoffId={id}
          onClose={() => {
            close()
            // The check may have updated the handoff.
            void refresh()
          }}
        />
      )}
    </Layout>
  )
}
