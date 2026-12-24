import React from 'react'
import { Link } from 'react-router-dom'
import type { Handoff, HandoffItem, User } from '../../types'
import { Button } from '../common/Button'

interface ReceiverPanelProps {
  handoff: Handoff
  items: HandoffItem[]
  user: User
  disabled: boolean
  onStartCheck: () => void
  onAccept: () => void
}

export const ReceiverPanel: React.FC<ReceiverPanelProps> = ({
  handoff,
  items,
  user,
  disabled,
  onStartCheck,
  onAccept,
}) => {
  const { check } = handoff
  const undecided = items.filter(
    (i) => i.proposed_to === user.id && i.transfer_state === 'PROPOSED' && !i.pending_decision,
  )
  const blocked = [
    undecided.length > 0 && `decide ${undecided.length} task(s)`,
    !check.passed && 'pass the check',
  ].filter(Boolean)

  return (
    <section aria-labelledby="accept-title" className="rounded-lg bg-white p-6 shadow">
      <h2 id="accept-title" className="mb-3 text-xl font-bold">
        Accept this handoff
      </h2>
      <ol className="list-decimal space-y-4 pl-5">
        <li>Read the handoff above.</li>
        <li>
          Accept, decline or query each task above.{' '}
          <strong>
            {undecided.length ? `${undecided.length} still to decide.` : 'All decided.'}
          </strong>
        </li>
        <li className="space-y-2">
          <p>
            Take the receiver check.{' '}
            {check.passed && <strong>Passed for the current content.</strong>}
          </p>
          {!check.passed &&
            (check.open_check_id ? (
              <p>
                <Link to={`/checks/${check.open_check_id}`} className="text-blue-700 underline">
                  Continue your open check
                </Link>
              </p>
            ) : check.attempts_left > 0 ? (
              <>
                <p id="check-explain">
                  When you start, this handoff is hidden from you while you answer a few questions
                  about it, one at a time. To pass, your first answer to every question must be
                  right. You can stop to read the handoff again at any point: this uses no attempt
                  the first two times, unless you had already missed a question.
                </p>
                <p className="text-sm">
                  Attempts left: {check.attempts_left}. Failed so far: {check.failed_count}.
                </p>
                <Button
                  aria-describedby="check-explain"
                  disabled={disabled}
                  onClick={onStartCheck}
                >
                  Start the check
                </Button>
              </>
            ) : (
              <p role="status">
                <strong>No check attempts left for this content.</strong> Talk to the sender and
                return the handoff to them, or use the emergency override.
              </p>
            ))}
        </li>
        <li className="space-y-2">
          <Button
            variant="success"
            disabled={disabled || blocked.length > 0}
            aria-describedby={blocked.length ? 'accept-blocked' : undefined}
            onClick={onAccept}
          >
            Accept handoff
          </Button>
          {blocked.length > 0 && (
            <p id="accept-blocked" className="text-sm">
              Before you can accept: {blocked.join(' and ')}.
            </p>
          )}
        </li>
      </ol>
    </section>
  )
}
