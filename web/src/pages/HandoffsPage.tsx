import React, { useCallback, useState } from 'react'
import { Plus } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { Button } from '../components/common/Button'
import { PageHeading } from '../components/common/PageHeading'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Field } from '../components/common/Field'
import { Navbar } from '../components/common/Navbar'
import { Pager } from '../components/common/Pager'
import { HandoffCard } from '../components/handoffs/HandoffCard'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import type { HandoffStatus } from '../types'
import { STATUS_LABELS } from '../utils/format'
import { canCreateRecords } from '../utils/permissions'

const PAGE_SIZE = 12

export const HandoffsPage: React.FC = () => {
  const [status, setStatus] = useState<HandoffStatus | ''>('')
  const [offset, setOffset] = useState(0)
  const { user } = useAuth()
  const load = useCallback(
    () => api.listHandoffs({ status: status || undefined, limit: PAGE_SIZE, offset }),
    [status, offset],
  )
  const { data, error, isLoading, reload } = useResource(load)
  const mayCreate = !!user && canCreateRecords(user)

  return (
    <>
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-8">
          <PageHeading className="text-3xl font-bold">Handoffs</PageHeading>
          {mayCreate && (
            <Link to="/handoffs/new" className="btn-primary inline-flex items-center gap-2">
              <Plus size={20} aria-hidden="true" /> New handoff
            </Link>
          )}
        </div>

        <div className="mb-6 max-w-xs">
          <Field label="Status">
            {(props) => (
              <select
                {...props}
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value as HandoffStatus | '')
                  setOffset(0)
                }}
                className="input-base"
              >
                <option value="">All</option>
                {Object.entries(STATUS_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            )}
          </Field>
        </div>

        <ErrorMessage message={error} />
        {error && !data && !isLoading && (
          <Button variant="secondary" className="mt-4" onClick={() => void reload()}>
            Try again
          </Button>
        )}

        {isLoading ? (
          <p className="text-center py-12 text-gray-600">Loading handoffs...</p>
        ) : data && data.items.length === 0 ? (
          <p className="text-center py-12 bg-white rounded-lg text-gray-600">No handoffs found</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {data?.items.map((handoff) => (
              <HandoffCard key={handoff.id} handoff={handoff} />
            ))}
          </div>
        )}

        {data && (
          <Pager total={data.total} limit={PAGE_SIZE} offset={offset} onChange={setOffset} />
        )}

      </main>
    </>
  )
}
