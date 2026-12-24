import React from 'react'
import type { Handoff } from '../../types'
import { formatDateTime } from '../../utils/format'

const SKIPPED: Record<string, string> = {
  CHECK_REQUIRED: 'the receiver check was not passed',
  UNDECIDED_TASKS: 'some tasks were not decided',
  ESCALATION_OPEN: 'an escalation was open',
}

/** What the sender should know: an override, and checks that failed or were closed. */
export const SafetyRecord: React.FC<{ handoff: Handoff }> = ({ handoff }) => {
  const { check, override } = handoff

  return (
    <section aria-labelledby="record-title" className="space-y-3 rounded-lg bg-white p-6 shadow">
      <h2 id="record-title" className="text-xl font-bold">
        Receiver check record
      </h2>
      {override && (
        <div className="rounded-lg border-2 border-red-400 bg-red-50 p-4 text-red-900">
          <h3 className="font-semibold">Accepted by emergency override</h3>
          <p>
            {formatDateTime(override.at)}. Reason: {override.reason}
          </p>
          <p>
            Skipped:{' '}
            {override.skipped.map((code) => SKIPPED[code] ?? code).join('; ') || 'nothing'}.
          </p>
        </div>
      )}
      <p>
        Failed checks: <strong>{check.failed_count}</strong>. Voided checks (closed before the
        end): <strong>{check.void_count}</strong>. Passed for the current content:{' '}
        <strong>{check.passed ? 'yes' : 'no'}</strong>.
      </p>
    </section>
  )
}
