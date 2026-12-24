import React from 'react'
import type { Fact, Handoff, HandoffItem } from '../../types'
import { fieldLabel } from '../../utils/findings'
import {
  ALLERGY_STATUS_LABELS,
  formatDateTime,
  PRIORITY_LABELS,
  SEVERITY_LABELS,
} from '../../utils/format'

const join = (parts: (string | undefined)[]) => parts.filter(Boolean).join(', ')

function factLine(fact: Fact): string {
  switch (fact.kind) {
    case 'MEDICATION': {
      const { drug, action, dose, route, frequency, reason } = fact.payload
      const what = join([`${action} ${drug}`, dose, route, frequency])
      return reason ? `${what}. Reason: ${reason}` : what
    }
    case 'ALLERGY': {
      const { substance, reaction, severity } = fact.payload
      return join([
        substance,
        reaction && `reaction: ${reaction}`,
        severity && `severity: ${severity.toLowerCase()}`,
      ])
    }
    case 'CONTINGENCY':
      return `If ${fact.payload.condition}: ${fact.payload.action}`
  }
}

const Facts: React.FC<{ title: string; facts: Fact[]; empty: string }> = ({
  title,
  facts,
  empty,
}) => (
  <div>
    <h3 className="mb-1 font-semibold">{title}</h3>
    {facts.length === 0 ? (
      <p className="text-gray-600">{empty}</p>
    ) : (
      <ul className="list-disc space-y-1 pl-5">
        {facts.map((fact) => (
          <li key={fact.id}>{factLine(fact)}</li>
        ))}
      </ul>
    )}
  </div>
)

export const HandoffContent: React.FC<{ handoff: Handoff; items: HandoffItem[] }> = ({
  handoff,
  items,
}) => {
  const of = (kind: Fact['kind']) => handoff.facts.filter((f) => f.kind === kind)
  const details = [
    [
      'Illness severity',
      handoff.illness_severity ? SEVERITY_LABELS[handoff.illness_severity] : 'Not set',
    ],
    ['Allergy status', ALLERGY_STATUS_LABELS[handoff.allergy_status]],
    ['Priority', PRIORITY_LABELS[handoff.priority]],
    ['Follow-up due', formatDateTime(handoff.follow_up_deadline)],
    ['From', handoff.created_by_email ?? 'Unknown'],
    ['To', handoff.assigned_to_email ?? 'Unknown'],
    ['Responsible now', handoff.responsible_email ?? 'Unknown'],
    ['Accepted', formatDateTime(handoff.accepted_at)],
    ['Completed', formatDateTime(handoff.completed_at)],
  ]
  const notes = [
    ['Notes on pending tests', handoff.pending_tests],
    ['Notes on medication changes', handoff.medication_changes],
    ['Additional notes', handoff.additional_notes],
  ]

  return (
    <section aria-labelledby="content-title" className="space-y-4 rounded-lg bg-white p-6 shadow">
      <h2 id="content-title" className="text-xl font-bold">
        Handoff
      </h2>
      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        {details.map(([term, value]) => (
          <div key={term}>
            <dt className="text-gray-600">{term}</dt>
            <dd className="font-semibold break-words">{value}</dd>
          </div>
        ))}
      </dl>
      <div>
        <h3 className="mb-1 font-semibold">Diagnosis summary</h3>
        <p className="whitespace-pre-line">{handoff.diagnosis_summary}</p>
      </div>
      <Facts title="Allergies" facts={of('ALLERGY')} empty="None listed" />
      <Facts title="Medication changes" facts={of('MEDICATION')} empty="None listed" />
      <Facts title="Contingency plans" facts={of('CONTINGENCY')} empty="None listed" />
      {notes.map(
        ([title, text]) =>
          text && (
            <div key={title}>
              <h3 className="mb-1 font-semibold">{title}</h3>
              <p className="whitespace-pre-line">{text}</p>
            </div>
          ),
      )}
      {handoff.acknowledged_warnings.length > 0 && (
        <div>
          <h3 className="mb-1 font-semibold">Warnings the sender submitted with</h3>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {handoff.acknowledged_warnings.map((w) => (
              <li key={`${w.code}|${w.field}`}>
                <strong>{fieldLabel(w.field, handoff.facts, items)}</strong>
                {` (${w.code.replace(/_/g, ' ').toLowerCase()}): ${w.reason}`}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
