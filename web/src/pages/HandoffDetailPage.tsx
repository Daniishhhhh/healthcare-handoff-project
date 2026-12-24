import React, { useCallback, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { api, leaveForCheck } from '../api/client'
import { errorCode, errorMessage } from '../api/errors'
import { Button } from '../components/common/Button'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Layout } from '../components/common/Layout'
import { Modal } from '../components/common/Modal'
import { PageHeading } from '../components/common/PageHeading'
import { HandoffContent } from '../components/handoffs/HandoffContent'
import { HandoffNotices } from '../components/handoffs/HandoffNotices'
import { ItemForm } from '../components/handoffs/ItemForm'
import { OverrideForm } from '../components/handoffs/OverrideForm'
import { ReasonForm } from '../components/handoffs/ReasonForm'
import { NoteForm } from '../components/handoffs/NoteForm'
import { ReassignForm } from '../components/handoffs/ReassignForm'
import { ReceiverPanel } from '../components/handoffs/ReceiverPanel'
import { SafetyRecord } from '../components/handoffs/SafetyRecord'
import { SubmitPanel } from '../components/handoffs/SubmitPanel'
import { TaskCard } from '../components/handoffs/TaskCard'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { useRun } from '../hooks/useRun'
import type { HandoffItem, User } from '../types'
import { STATUS_BADGES, STATUS_LABELS } from '../utils/format'
import { handoffPermissions } from '../utils/permissions'

type Dialog = 'item' | 'escalate' | 'resolve' | null

export const HandoffDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuth()
  // A new handoff starts with fresh state.
  return <HandoffDetail key={id} id={id!} user={user!} />
}

const Back = () => (
  <Link to="/handoffs" className="mb-6 inline-flex items-center gap-2 text-blue-700">
    <ArrowLeft size={20} aria-hidden="true" /> Back to handoffs
  </Link>
)

const HandoffDetail: React.FC<{ id: string; user: User }> = ({ id, user }) => {
  const loadHandoff = useCallback(() => api.getHandoff(id), [id])
  const loadItems = useCallback(() => api.listItems(id), [id])
  const handoffResource = useResource(loadHandoff)
  const itemsResource = useResource(loadItems)
  const navigate = useNavigate()
  const [dialog, setDialog] = useState<Dialog>(null)
  const [editing, setEditing] = useState<HandoffItem | null>(null)
  // "check.passed" stays true once an accept has used the pass. After an escalation is
  // resolved the handoff is pending again and needs a new one.
  const [passUsed, setPassUsed] = useState(false)
  const [starting, setStarting] = useState(false)
  const [error, setError] = useState('')

  const reload = () => Promise.all([handoffResource.reload(), itemsResource.reload()])
  // A refusal may name tasks: read their titles afresh.
  const explain = async (failure: unknown) => {
    if (errorCode(failure) === 'CHECK_REQUIRED') setPassUsed(true)
    const fresh = await api.listItems(id).catch(() => null)
    return errorMessage(failure, fresh?.items)
  }
  const { run: write, busy: writing } = useRun(reload, explain)
  const busy = starting ? 'check' : writing

  const run = (name: string, request: () => Promise<unknown>, success: string) => {
    setError('')
    return write(name, request, success)
  }

  const act = async (name: string, request: () => Promise<unknown>, success: string) =>
    setError(await run(name, request, success))

  // Not through run(): nothing of the handoff may be loaded once the check is open.
  const startCheck = async () => {
    if (busy) return
    setStarting(true)
    setError('')
    try {
      leaveForCheck((await api.startCheck(id)).id)
    } catch (err) {
      setError(errorMessage(err))
      await reload()
      setStarting(false)
    }
  }

  const handoff = handoffResource.data
  if (!handoff) {
    return (
      <Layout>
        <Back />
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
  const items = itemsResource.data?.items
  const close = () => {
    setDialog(null)
    setEditing(null)
  }

  const names = new Map([
    [handoff.created_by, handoff.created_by_email],
    [handoff.assigned_to, handoff.assigned_to_email],
    [handoff.responsible_id, handoff.responsible_email],
  ])

  /** For forms in a dialog: close it on success, otherwise hand back the error. */
  const runInDialog = async (name: string, request: () => Promise<unknown>, success: string) => {
    const failure = await run(name, request, success)
    if (!failure) close()
    return failure
  }

  return (
    <Layout>
      <Back />
      <div className="space-y-6">
        <ErrorMessage message={error} />
        <ErrorMessage message={handoffResource.error} quiet />

        <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg bg-white p-6 shadow">
          <PageHeading className="text-2xl font-bold">
            {handoff.patient_name ?? 'Patient handoff'}
          </PageHeading>
          <p>
            Status:{' '}
            <span className={STATUS_BADGES[handoff.status]}>{STATUS_LABELS[handoff.status]}</span>
          </p>
        </div>

        <HandoffNotices handoff={handoff} />

        {can.edit && (
          <Button
            variant="secondary"
            disabled={!!busy}
            onClick={() => navigate(`/handoffs/${id}/edit`)}
          >
            Edit draft
          </Button>
        )}

        {(can.sender || can.admin || handoff.override) && <SafetyRecord handoff={handoff} />}

        <HandoffContent handoff={handoff} items={items ?? []} />

        <section aria-labelledby="tasks-title" className="space-y-3 rounded-lg bg-white p-6 shadow">
          <div className="flex items-center justify-between gap-2">
            <h2 id="tasks-title" className="text-xl font-bold">
              Tasks {items && `(${items.length})`}
            </h2>
            {can.addItem && (
              <Button size="sm" disabled={!!busy} onClick={() => setDialog('item')}>
                Add task
              </Button>
            )}
          </div>
          <ErrorMessage message={itemsResource.error} quiet />
          {!items && itemsResource.isLoading && <p>Loading tasks...</p>}
          {items?.length === 0 && <p className="text-gray-600">No tasks yet</p>}
          <ul className="space-y-3">
            {items?.map((item) => (
              <TaskCard
                key={item.id}
                handoffId={id}
                status={handoff.status}
                item={item}
                user={user}
                nameOf={(userId) => names.get(userId) ?? null}
                disabled={!!busy}
                run={run}
                onEdit={can.edit ? () => setEditing(item) : undefined}
              />
            ))}
          </ul>
        </section>

        {can.edit && items && (
          <SubmitPanel
            handoff={handoff}
            items={items}
            disabled={!!busy}
            onSubmit={(acknowledgements, at) =>
              run('submit', () => api.submit(id, acknowledgements, at), 'Submitted for review')
            }
          />
        )}

        {can.review && items && (
          <ReceiverPanel
            handoff={
              passUsed ? { ...handoff, check: { ...handoff.check, passed: false } } : handoff
            }
            items={items}
            user={user}
            disabled={!!busy}
            onStartCheck={() => void startCheck()}
            onAccept={() => void act('accept', () => api.accept(id, version), 'Handoff accepted')}
          />
        )}

        {can.returnToSender && (
          <section aria-labelledby="return-title" className="rounded-lg bg-white p-6 shadow">
            <h2 id="return-title" className="mb-2 text-lg font-bold">
              Return to sender
            </h2>
            <p className="mb-3">
              Sends the handoff back to a draft so that the sender can change it. Recorded
              decisions and any check are discarded.
            </p>
            <NoteForm
              label="Reason for returning"
              submitLabel="Return to sender"
              variant="secondary"
              maxLength={255}
              disabled={!!busy}
              onSubmit={(reason) =>
                run('return', () => api.returnToSender(id, reason), 'Handoff returned')
              }
            />
          </section>
        )}

        {can.reassign && (
          <ReassignForm
            label="Reassign responsibility and that person's open tasks (admin)"
            disabled={!!busy}
            onSubmit={(to, reason) =>
              run('reassign', () => api.reassignHandoff(id, to, reason), 'Handoff reassigned')
            }
          />
        )}

        {can.override && (
          <OverrideForm
            disabled={!!busy}
            onSubmit={(reason) =>
              run('override', () => api.override(id, reason, version), 'Accepted by override')
            }
          />
        )}

        <div className="flex flex-wrap gap-3">
          {can.complete && (
            <Button
              variant="success"
              isLoading={busy === 'complete'}
              disabled={!!busy}
              onClick={() => act('complete', () => api.complete(id, version), 'Handoff completed')}
            >
              Complete handoff
            </Button>
          )}
          {can.resolve && (
            <Button disabled={!!busy} onClick={() => setDialog('resolve')}>
              Resolve escalation
            </Button>
          )}
          {can.escalate && (
            <Button variant="danger" disabled={!!busy} onClick={() => setDialog('escalate')}>
              Escalate
            </Button>
          )}
        </div>
      </div>

      <Modal isOpen={dialog === 'item'} onClose={close} title="Add Task">
        <ItemForm
          onCancel={close}
          onAdd={(item) => runInDialog('item', () => api.addItem(id, item), 'Task added')}
        />
      </Modal>

      <Modal isOpen={!!editing} onClose={close} title="Edit Task">
        {editing && (
          <ItemForm
            item={editing}
            onCancel={close}
            onSave={(changes) =>
              runInDialog(
                'edit',
                () => api.editItem(id, editing.id, changes, editing.version),
                'Task corrected',
              )
            }
          />
        )}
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
    </Layout>
  )
}
