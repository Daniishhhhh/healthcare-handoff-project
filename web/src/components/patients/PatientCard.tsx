import React from 'react'
import { Calendar, User } from 'lucide-react'
import type { Patient } from '../../types'
import { formatDate } from '../../utils/format'

export const PatientCard: React.FC<{ patient: Patient }> = ({ patient }) => (
  <article className="card">
    <h2 className="text-lg font-semibold flex items-center gap-2">
      <User size={20} className="text-blue-600" aria-hidden="true" />
      {patient.name}
    </h2>
    <p className="text-gray-600 text-sm mt-2">MRN: {patient.mrn}</p>
    <p className="text-gray-600 text-sm flex items-center gap-2 mt-2">
      <Calendar size={16} aria-hidden="true" />
      {/* A date of birth has no time zone, so it is shown as sent. */}
      DOB: {patient.date_of_birth?.slice(0, 10) ?? 'not recorded'}
    </p>
    <p className="text-gray-500 text-xs mt-4">Created: {formatDate(patient.created_at)}</p>
  </article>
)
