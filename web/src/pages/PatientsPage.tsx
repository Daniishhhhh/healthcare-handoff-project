import React, { useCallback, useState } from 'react'
import { Plus } from 'lucide-react'
import { api } from '../api/client'
import { Button } from '../components/common/Button'
import { PageHeading } from '../components/common/PageHeading'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Modal } from '../components/common/Modal'
import { Navbar } from '../components/common/Navbar'
import { Pager } from '../components/common/Pager'
import { PatientCard } from '../components/patients/PatientCard'
import { PatientForm } from '../components/patients/PatientForm'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { canCreateRecords } from '../utils/permissions'

const PAGE_SIZE = 12

export const PatientsPage: React.FC = () => {
  const [showForm, setShowForm] = useState(false)
  const [offset, setOffset] = useState(0)
  const { user } = useAuth()
  const load = useCallback(() => api.listPatients({ limit: PAGE_SIZE, offset }), [offset])
  const { data, error, isLoading, reload } = useResource(load)
  const mayCreate = !!user && canCreateRecords(user)

  return (
    <>
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-8">
          <PageHeading className="text-3xl font-bold">Patients</PageHeading>
          {mayCreate && (
            <Button onClick={() => setShowForm(true)}>
              <Plus size={20} aria-hidden="true" /> New Patient
            </Button>
          )}
        </div>

        <ErrorMessage message={error} />
        {error && !data && !isLoading && (
          <Button variant="secondary" className="mt-4" onClick={() => void reload()}>
            Try again
          </Button>
        )}

        {isLoading ? (
          <p className="text-center py-12 text-gray-600">Loading patients...</p>
        ) : data && data.items.length === 0 ? (
          <p className="text-center py-12 bg-white rounded-lg text-gray-600">No patients found</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {data?.items.map((patient) => (
              <PatientCard key={patient.id} patient={patient} />
            ))}
          </div>
        )}

        {data && (
          <Pager total={data.total} limit={PAGE_SIZE} offset={offset} onChange={setOffset} />
        )}

        <Modal isOpen={showForm} onClose={() => setShowForm(false)} title="Create New Patient">
          <PatientForm
            onSuccess={() => {
              setShowForm(false)
              void reload()
            }}
            onCancel={() => setShowForm(false)}
          />
        </Modal>
      </main>
    </>
  )
}
