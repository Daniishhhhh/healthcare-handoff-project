import React from 'react'
import { Link } from 'react-router-dom'
import { Clock, AlertCircle, CheckCircle } from 'lucide-react'
import { isLocked, type Handoff, type HandoffEntry, type Priority } from '../../types'
import { formatDateTime, PRIORITY_LABELS, STATUS_BADGES, STATUS_LABELS } from '../../utils/format'

const priorityColors: Record<Priority, string> = {
  LOW: 'text-green-700',
  MEDIUM: 'text-yellow-700',
  HIGH: 'text-orange-700',
  CRITICAL: 'text-red-700 font-bold',
}

export const HandoffCard: React.FC<{ handoff: HandoffEntry }> = ({ handoff }) =>
  isLocked(handoff) ? (
    <Link to={`/checks/${handoff.check_id}`} className="card block">
      <h2 className="text-lg font-semibold">{handoff.patient_name ?? 'Patient handoff'}</h2>
      <p className="mt-2 text-gray-700">
        Locked while your check is open. Open this to continue the check.
      </p>
    </Link>
  ) : (
    <FullCard handoff={handoff} />
  )

const FullCard: React.FC<{ handoff: Handoff }> = ({ handoff }) => (
  <Link to={`/handoffs/${handoff.id}`} className="card block">
    <div className="flex items-start justify-between gap-2 mb-3">
      <div>
        <h2 className="text-lg font-semibold">{handoff.patient_name ?? 'Patient handoff'}</h2>
        <p className="text-gray-600 text-sm">
          {handoff.created_by_email ?? 'Unknown'} to {handoff.assigned_to_email ?? 'Unknown'}
        </p>
      </div>
      <span className={STATUS_BADGES[handoff.status]}>{STATUS_LABELS[handoff.status]}</span>
    </div>

    <p className="text-gray-700 mb-2">{handoff.diagnosis_summary}</p>

    <div className="space-y-2 text-sm">
      <p className={priorityColors[handoff.priority]}>
        Priority: {PRIORITY_LABELS[handoff.priority]}
      </p>
      <p className="flex items-center gap-2 text-gray-600">
        <Clock size={16} aria-hidden="true" />
        Due: {formatDateTime(handoff.follow_up_deadline)}
      </p>
      {handoff.is_ready && (
        <p className="flex items-center gap-2 text-green-700">
          <CheckCircle size={16} aria-hidden="true" />
          Readiness checks passed
        </p>
      )}
      {handoff.returned && (
        <p className="rounded border border-yellow-400 bg-yellow-50 p-2 break-words">
          Returned: {handoff.returned.reason}
        </p>
      )}
      {handoff.status === 'ESCALATED' && (
        <p className="flex items-center gap-2 rounded border border-red-200 bg-red-50 p-2 text-red-700">
          <AlertCircle size={16} aria-hidden="true" />
          Needs attention{handoff.escalation && `: ${handoff.escalation.reason}`}
        </p>
      )}
    </div>
  </Link>
)
