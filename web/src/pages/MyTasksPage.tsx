import React from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { PageHeading } from '../components/common/PageHeading'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Layout } from '../components/common/Layout'
import { TaskCard } from '../components/handoffs/TaskCard'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { useRun } from '../hooks/useRun'
import { isLocked, type Handoff, type LockedHandoff, type MyTask } from '../types'

// The task list does not say what state each handoff is in; the handoff list does.
async function load() {
  const [tasks, list] = await Promise.all([api.myTasks(), api.listHandoffs({ limit: 100 })])
  const handoffs = new Map<string, Handoff>()
  for (const entry of list.items) if (!isLocked(entry)) handoffs.set(entry.id, entry)
  return { tasks, handoffs }
}

export const MyTasksPage: React.FC = () => {
  const { user } = useAuth()
  const { data, error, isLoading, reload } = useResource(load)
  const { run, busy } = useRun(reload)

  const list = (title: string, intro: string, entries: (MyTask | LockedHandoff)[]) => (
    <section aria-label={title} className="space-y-3 rounded-lg bg-white p-6 shadow">
      <h2 className="text-xl font-bold">
        {title} ({entries.length})
      </h2>
      <p className="text-sm text-gray-700">{intro}</p>
      {entries.length === 0 && <p className="text-gray-600">None</p>}
      <ul className="space-y-3">
        {entries.map((entry, index) => {
          if (isLocked(entry)) {
            return (
              <li key={`${entry.check_id}:${index}`} className="rounded-lg border bg-gray-50 p-4">
                {entry.patient_name ?? 'A patient'}: locked while your check is open.{' '}
                <Link to={`/checks/${entry.check_id}`} className="text-blue-700 underline">
                  Continue the check
                </Link>
              </li>
            )
          }
          const handoff = data?.handoffs.get(entry.handoff_id)
          const names = new Map(
            handoff && [
              [handoff.created_by, handoff.created_by_email],
              [handoff.assigned_to, handoff.assigned_to_email],
              [handoff.responsible_id, handoff.responsible_email],
            ],
          )
          return (
            <TaskCard
              key={entry.id}
              handoffId={entry.handoff_id}
              status={handoff?.status ?? null}
              item={entry}
              user={user!}
              nameOf={(id) => names.get(id) ?? null}
              disabled={!!busy}
              run={run}
            >
              <p className="text-sm">
                Patient:{' '}
                <Link to={`/handoffs/${entry.handoff_id}`} className="text-blue-700 underline">
                  {entry.patient_name ?? 'Unknown'}
                </Link>
              </p>
            </TaskCard>
          )
        })}
      </ul>
    </section>
  )

  return (
    <Layout>
      <div className="space-y-6">
        <PageHeading className="text-2xl font-bold">My tasks</PageHeading>
        <ErrorMessage message={error} quiet={!!data} />
        {!data && isLoading && <p>Loading...</p>}
        {data && (
          <>
            {list(
              'Offered to me',
              'Not yours until you accept, and, during review, until you accept the handoff.',
              data.tasks.proposed,
            )}
            {list(
              'Still yours',
              'Open tasks you own. One you proposed to someone stays yours until they take it.',
              data.tasks.owned,
            )}
          </>
        )}
      </div>
    </Layout>
  )
}
