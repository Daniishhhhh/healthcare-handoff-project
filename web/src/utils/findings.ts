import type { Fact, Finding, HandoffItem } from '../types'

export const findingKey = (f: { code: string; field: string }) => `${f.code}|${f.field}`

const words = (name: string) => name.replace(/_/g, ' ')

/** "facts[<id>].dose" as a person would say it. */
export function fieldLabel(field: string, facts: Fact[], items: HandoffItem[]): string {
  const match = /^(facts|items)\[(.+?)\](?:\.(.+))?$/.exec(field)
  if (!match) return words(field)
  const [, list, id, part] = match
  let name: string
  if (list === 'items') {
    const item = items.find((i) => i.id === id)
    name = item ? `Task "${item.title}"` : 'A task'
  } else {
    const fact = facts.find((f) => f.id === id)
    if (!fact) name = 'An entry'
    else if (fact.kind === 'MEDICATION') name = `Medication "${fact.payload.drug}"`
    else if (fact.kind === 'ALLERGY') name = `Allergy "${fact.payload.substance}"`
    else name = `Contingency plan "${fact.payload.condition}"`
  }
  return part ? `${name}, ${words(part)}` : name
}

export const findingText = (f: Finding) => (f.fix ? `${f.message} ${f.fix}` : f.message)
