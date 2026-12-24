import React from 'react'
import { Link } from 'react-router-dom'
import { Users, ClipboardList, Clock, AlertCircle } from 'lucide-react'
import { api } from '../api/client'
import { PageHeading } from '../components/common/PageHeading'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Navbar } from '../components/common/Navbar'
import { useAuth } from '../hooks/useAuth'
import { useResource } from '../hooks/useResource'
import { formatDate } from '../utils/format'

// A list's "total" is the count, so one row is enough to ask for.
async function loadStats() {
  const [patients, handoffs, pending, escalated] = await Promise.all([
    api.listPatients({ limit: 1 }),
    api.listHandoffs({ limit: 1 }),
    api.listHandoffs({ limit: 1, status: 'PENDING_REVIEW' }),
    api.listHandoffs({ limit: 1, status: 'ESCALATED' }),
  ])
  return {
    patients: patients.total,
    handoffs: handoffs.total,
    pending: pending.total,
    escalated: escalated.total,
  }
}

const cards = [
  { key: 'patients', label: 'Total Patients', to: '/patients', icon: Users, color: 'text-blue-600' },
  { key: 'handoffs', label: 'Total Handoffs', to: '/handoffs', icon: ClipboardList, color: 'text-green-600' },
  { key: 'pending', label: 'Pending Review', to: '/handoffs', icon: Clock, color: 'text-orange-600' },
  { key: 'escalated', label: 'Escalated', to: '/handoffs', icon: AlertCircle, color: 'text-red-600' },
] as const

export const DashboardPage: React.FC = () => {
  const { user } = useAuth()
  const { data, error } = useResource(loadStats)

  return (
    <>
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 py-8">
        <PageHeading className="text-3xl font-bold mb-8 break-words">Welcome, {user?.email}!</PageHeading>

        <ErrorMessage message={error} />

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          {cards.map(({ key, label, to, icon: Icon, color }) => (
            <Link key={key} to={to} className="card flex items-center justify-between">
              <div>
                <p className="text-gray-600 text-sm">{label}</p>
                <p className="text-3xl font-bold">{data ? data[key] : '-'}</p>
              </div>
              <Icon className={color} size={32} aria-hidden="true" />
            </Link>
          ))}
        </div>

        <dl className="bg-white rounded-lg shadow p-6 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <dt className="text-sm text-gray-600">Your Role</dt>
            <dd className="text-lg font-semibold">{user?.role.toUpperCase()}</dd>
          </div>
          <div>
            <dt className="text-sm text-gray-600">Member Since</dt>
            <dd className="text-lg font-semibold">{formatDate(user?.created_at ?? null)}</dd>
          </div>
        </dl>
      </main>
    </>
  )
}
