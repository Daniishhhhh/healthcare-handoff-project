// Which actions to offer. The server enforces the rules; this only hides
// buttons that would be refused.
import type { Handoff, User } from '../types'

export const canCreateRecords = (user: User) => user.role === 'doctor' || user.role === 'admin'

export function handoffPermissions(handoff: Handoff, user: User) {
  const sender = handoff.created_by === user.id
  const receiver = handoff.assigned_to === user.id
  const participant = sender || receiver || user.role === 'admin'
  const { status } = handoff

  return {
    edit: sender && status === 'DRAFT',
    submit: sender && status === 'DRAFT',
    accept: receiver && status === 'PENDING_REVIEW',
    complete: participant && status === 'ACCEPTED',
    escalate: participant && status !== 'COMPLETED' && status !== 'ESCALATED',
    resolve: participant && status === 'ESCALATED',
    checkReadiness: participant && status !== 'COMPLETED',
    addItem: participant && status !== 'COMPLETED',
    updateItem: (assignedTo: string | null) =>
      status !== 'COMPLETED' && (participant || assignedTo === user.id),
  }
}
