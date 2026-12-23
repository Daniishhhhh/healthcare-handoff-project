import React, { useCallback, useState } from 'react'
import { Plus } from 'lucide-react'
import { api } from '../api/client'
import { Button } from '../components/common/Button'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Field } from '../components/common/Field'
import { Modal } from '../components/common/Modal'
import { Navbar } from '../components/common/Navbar'
import { Pager } from '../components/common/Pager'
import { HandoffCard } from '../components/handoffs/HandoffCard'
import { HandoffForm } from '../components/handoffs/HandoffForm'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { useToast } from '../hooks/useToast'
import type { HandoffStatus } from '../types'
import { STATUS_LABELS } from '../utils/format'
import { canCreateRecords } from '../utils/permissions'

const PAGE_SIZE = 12

export const HandoffsPage: React.FC = () => {
  const [showForm, setShowForm] = useState(false)
  const [status, setStatus] = useState<HandoffStatus | ''>('')
  const [offset, setOffset] = useState(0)
  const { user } = useAuth()
  const { addToast } = useToast()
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
          <h1 className="text-3xl font-bold">Handoffs</h1>
          {mayCreate && (
            <Button onClick={() => setShowForm(true)}>
              <Plus size={20} aria-hidden="true" /> New Handoff
            </Button>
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

        <Modal
          isOpen={showForm}
          onClose={() => setShowForm(false)}
          title="Create New Handoff"
          size="lg"
        >
          <HandoffForm
            onSaved={() => {
              setShowForm(false)
              addToast('Handoff created successfully', 'success')
              void reload()
            }}
            onCancel={() => setShowForm(false)}
          />
        </Modal>
      </main>
    </>
  )
}
