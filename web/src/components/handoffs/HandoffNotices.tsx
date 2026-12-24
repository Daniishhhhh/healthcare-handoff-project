import React from 'react'
import type { Handoff } from '../../types'
import { formatDateTime } from '../../utils/format'

/** Why the handoff is where it is: returned to the sender, or escalated. */
export const HandoffNotices: React.FC<{ handoff: Handoff }> = ({ handoff }) => {
  const { returned, escalation } = handoff

  return (
    <>
      {returned && (
        <section
          aria-labelledby="returned-title"
          className="rounded-lg border-2 border-yellow-500 bg-yellow-50 p-4"
        >
          <h2 id="returned-title" className="font-semibold">
            Returned to the sender
          </h2>
          <p className="whitespace-pre-line break-words">Reason: {returned.reason}</p>
          <p className="text-sm">
            {returned.by_email ?? 'Unknown'}, {formatDateTime(returned.at)}
          </p>
        </section>
      )}
      {escalation && (
        <section
          aria-labelledby="escalation-title"
          className="rounded-lg border-2 border-red-400 bg-red-50 p-4 text-red-900"
        >
          <h2 id="escalation-title" className="font-semibold">
            Escalated
          </h2>
          <p className="whitespace-pre-line break-words">Reason: {escalation.reason}</p>
          {escalation.action_taken && (
            <p className="break-words">Action taken: {escalation.action_taken}</p>
          )}
          <p className="text-sm">
            {escalation.by_email ?? 'Raised automatically'}, {formatDateTime(escalation.at)}
          </p>
        </section>
      )}
    </>
  )
}
