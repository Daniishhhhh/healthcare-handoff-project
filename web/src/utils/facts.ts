// Between the editor's text rows and the fact payloads of the contract.
import type { Fact, NewFact } from '../types'

export interface Column {
  name: string
  label: string
  required?: boolean
  /** A choice list instead of free text; the first option is the empty one. */
  options?: [value: string, label: string][]
}

export type Row = { key: number; values: Record<string, string> }

let lastKey = 0
export const newRow = (values: Record<string, string> = {}): Row => ({ key: ++lastKey, values })

const choices = (empty: string, values: string[]): [string, string][] => [
  ['', empty],
  ...values.map((v): [string, string] => [v, v[0] + v.slice(1).toLowerCase()]),
]

export const FACT_GROUPS: {
  kind: NewFact['kind']
  title: string
  noun: string
  columns: Column[]
}[] = [
  {
    kind: 'MEDICATION',
    title: 'Medications',
    noun: 'Medication',
    columns: [
      { name: 'drug', label: 'Drug', required: true },
      {
        name: 'action',
        label: 'Change',
        required: true,
        options: choices('Choose a change', ['START', 'STOP', 'INCREASE', 'DECREASE', 'HOLD']),
      },
      { name: 'dose', label: 'Dose' },
      { name: 'route', label: 'Route' },
      { name: 'frequency', label: 'Frequency' },
      { name: 'reason', label: 'Reason' },
    ],
  },
  {
    kind: 'ALLERGY',
    title: 'Allergies',
    noun: 'Allergy',
    columns: [
      { name: 'substance', label: 'Substance', required: true },
      { name: 'reaction', label: 'Reaction' },
      {
        name: 'severity',
        label: 'Severity of reaction',
        options: choices('Not recorded', ['MILD', 'MODERATE', 'SEVERE']),
      },
    ],
  },
  {
    kind: 'CONTINGENCY',
    title: 'Contingency plans',
    noun: 'Plan',
    columns: [
      { name: 'condition', label: 'If this happens', required: true },
      { name: 'action', label: 'Do this', required: true },
    ],
  },
]

export type FactRowState = Record<NewFact['kind'], Row[]>

export function toRows(facts: Fact[] = []): FactRowState {
  const of = (kind: NewFact['kind']) =>
    facts
      .filter((f) => f.kind === kind)
      .map((f) =>
        newRow(
          Object.fromEntries(Object.entries(f.payload).map(([k, v]) => [k, String(v ?? '')])),
        ),
      )
  return { MEDICATION: of('MEDICATION'), ALLERGY: of('ALLERGY'), CONTINGENCY: of('CONTINGENCY') }
}

/** Blank optional values are left out. Columns decide the order, so results compare. */
export function toFacts(rows: FactRowState): NewFact[] {
  return FACT_GROUPS.flatMap(({ kind, columns }) =>
    rows[kind].map(
      (row) =>
        ({
          kind,
          payload: Object.fromEntries(
            columns
              .map(({ name }) => [name, (row.values[name] ?? '').trim()])
              .filter(([, value]) => value),
          ),
        }) as NewFact,
    ),
  )
}
