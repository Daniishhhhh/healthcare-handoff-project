// Which actions to offer. The server enforces the rules (app/domain/custody.py);
// this only hides buttons that would be refused.
import type { Handoff, HandoffItem, User } from '../types'

export const canCreateRecords = (user: User) => user.role === 'doctor' || user.role === 'admin'

export function handoffPermissions(handoff: Handoff, user: User) {
  const sender = handoff.created_by === user.id
  const receiver = handoff.assigned_to === user.id
  const admin = user.role === 'admin'
  const participant = sender || receiver || admin || handoff.responsible_id === user.id
  const { status } = handoff

  return {
    sender,
    receiver,
    admin,
    edit: sender && status === 'DRAFT',
    review: receiver && status === 'PENDING_REVIEW',
    override: receiver && (status === 'PENDING_REVIEW' || status === 'ESCALATED'),
    returnToSender: (sender || receiver) && status === 'PENDING_REVIEW',
    complete: participant && status === 'ACCEPTED',
    escalate: participant && (status === 'PENDING_REVIEW' || status === 'ACCEPTED'),
    resolve: participant && status === 'ESCALATED',
    // a receiver may not add to a draft: a replaced receiver must not keep access
    addItem: participant && ((status === 'DRAFT' && !receiver) || status === 'ACCEPTED'),
    reassign: admin && status !== 'COMPLETED',
  }
}

export function itemPermissions(item: HandoffItem, status: Handoff['status'] | null, user: User) {
  const owner = item.owner_id === user.id
  const admin = user.role === 'admin'
  const done = item.status === 'COMPLETED'
  // An unknown status (handoff not among those loaded) is left for the server to judge.
  const is = (...allowed: Handoff['status'][]) => status === null || allowed.includes(status)

  return {
    work: (owner || admin) && is('ACCEPTED', 'ESCALATED'),
    decide:
      item.proposed_to === user.id &&
      item.transfer_state === 'PROPOSED' &&
      is('PENDING_REVIEW', 'ACCEPTED'),
    reply: owner && item.transfer_state === 'QUERIED' && is('ACCEPTED'),
    propose:
      owner &&
      !done &&
      item.transfer_state !== 'PROPOSED' &&
      item.transfer_state !== 'QUERIED' &&
      is('ACCEPTED'),
    reassign: admin && !done && status !== 'COMPLETED',
  }
}
