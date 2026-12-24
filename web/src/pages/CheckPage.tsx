// The receiver check. This page loads the check only: while one is open, nothing of
// the handoff itself may be on screen or in memory. It is reached by a full page load.
import React, { useCallback, useEffect, useId, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { errorMessage } from '../api/errors'
import { Button } from '../components/common/Button'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Layout } from '../components/common/Layout'
import { OverrideForm } from '../components/handoffs/OverrideForm'
import { useResource } from '../hooks/useResource'
import { useToast } from '../hooks/useToast'
import type { Check, CheckQuestion } from '../types'

export const CheckPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  return <CheckView key={id} id={id!} />
}

/** A heading that takes focus when it appears, so a screen reader reads the new step. */
const StepHeading: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const ref = useRef<HTMLHeadingElement>(null)
  useEffect(() => ref.current?.focus(), [])
  return (
    <h2 ref={ref} tabIndex={-1} className="text-xl font-bold">
      {children}
    </h2>
  )
}

const QuestionForm: React.FC<{
  question: CheckQuestion
  /** Its place among the questions; follow-ups are not counted. */
  number: number
  disabled: boolean
  onAnswer: (optionId: string) => void
}> = ({ question, number, disabled, onAnswer }) => {
  const name = useId()
  const [selected, setSelected] = useState('')
  const [missing, setMissing] = useState(false)

  return (
    <form
      noValidate
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault()
        if (selected) onAnswer(selected)
        else setMissing(true)
      }}
    >
      <StepHeading>
        {question.is_follow_up ? 'Follow-up question (it does not count)' : `Question ${number}`}
      </StepHeading>
      <fieldset className="space-y-2">
        <legend className="mb-2 text-lg font-medium">{question.prompt}</legend>
        {question.options.map((option) => (
          <label key={option.id} className="flex items-start gap-3 rounded-lg border p-3">
            <input
              type="radio"
              name={name}
              className="mt-1"
              checked={selected === option.id}
              onChange={() => {
                setSelected(option.id)
                setMissing(false)
              }}
            />
            {option.text}
          </label>
        ))}
      </fieldset>
      <ErrorMessage message={missing ? 'Choose one answer.' : ''} />
      <Button type="submit" disabled={disabled}>
        Submit answer
      </Button>
    </form>
  )
}

const Failed: React.FC<{ handoffId: string }> = ({ handoffId }) => {
  // The check is over, so the handoff may be read; only the count is kept.
  const load = useCallback(
    () => api.getHandoff(handoffId).then((h) => h.check.attempts_left),
    [handoffId],
  )
  const { data: left, error } = useResource(load)

  return (
    <>
      <StepHeading>Check not passed</StepHeading>
      <ErrorMessage message={error} />
      {left === 0 ? (
        <p>
          No attempts are left for this content. Talk to the sender and return the handoff to them
          from the handoff page, or use the emergency override.
        </p>
      ) : (
        <p>
          Read the handoff again, then start a new check.
          {left !== null && ` Attempts left: ${left}.`}
        </p>
      )}
    </>
  )
}

const Outcome: React.FC<{ check: Check }> = ({ check }) => {
  switch (check.status) {
    case 'PASSED':
      return (
        <>
          <StepHeading>Check passed</StepHeading>
          <p>
            You have not accepted yet. Go to the handoff, finish any task decisions, then choose
            "Accept handoff".
          </p>
        </>
      )
    case 'FAILED':
      return <Failed handoffId={check.handoff_id} />
    case 'VOID':
      return (
        <>
          <StepHeading>This check was closed</StepHeading>
          <p>No attempt was used. Read the handoff, then start a new check.</p>
        </>
      )
    case 'CONSUMED':
      return (
        <>
          <StepHeading>This check has been used</StepHeading>
          <p>The handoff was accepted with it. Nothing more to do here.</p>
        </>
      )
    default:
      return (
        <>
          <StepHeading>No question to show</StepHeading>
          <p>Read the handoff again, then start a new check.</p>
        </>
      )
  }
}

const CheckView: React.FC<{ id: string }> = ({ id }) => {
  const load = useCallback(() => api.getCheck(id), [id])
  const resource = useResource(load)
  // The newest state from an answer; before the first one, the loaded state.
  const [answered, setAnswered] = useState<Check | null>(null)
  /** Set after a wrong answer: shown before anything that follows. */
  const [missed, setMissed] = useState<{ sourceLine: string | null } | null>(null)
  const [announce, setAnnounce] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const running = useRef(false)
  const navigate = useNavigate()
  const { addToast } = useToast()
  const check = answered ?? resource.data

  /** One write at a time; a second click is ignored. */
  const write = async (request: () => Promise<void>) => {
    if (running.current) return 'Another action is still running.'
    running.current = true
    setBusy(true)
    setError('')
    let failure = ''
    try {
      await request()
    } catch (err) {
      failure = errorMessage(err)
    }
    running.current = false
    setBusy(false)
    return failure
  }

  const answer = async (questionId: string, optionId: string) => {
    const failure = await write(async () => {
      const result = await api.answerCheck(id, questionId, optionId)
      setAnswered(result.check)
      setAnnounce(result.correct ? 'Correct.' : 'Not correct.')
      if (!result.correct) setMissed({ sourceLine: result.source_line })
    })
    if (failure) {
      setError(failure)
      // The check may have moved on in another tab.
      setAnswered(null)
      void resource.reload()
    }
  }

  const handoffPage = check ? `/handoffs/${check.handoff_id}` : '/handoffs'

  const readAgain = async () => {
    const failure = await write(async () => {
      await api.reopenCheck(id)
      navigate(handoffPage, { replace: true })
    })
    if (failure) {
      setError(failure)
      setAnswered(null)
      void resource.reload()
    }
  }

  if (!check) {
    return (
      <Layout>
        {resource.isLoading ? <p>Loading the check...</p> : null}
        <ErrorMessage message={resource.error} />
        <p className="mt-4">
          <Link to="/handoffs" className="text-blue-700 underline">
            Back to handoffs
          </Link>
        </p>
      </Layout>
    )
  }

  const open = check.status === 'OPEN'

  return (
    <Layout>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold">Receiver check</h1>
        <p role="status" className="sr-only">
          {announce}
        </p>
        <ErrorMessage message={error} />

        <div className="space-y-4 rounded-lg bg-white p-6 shadow">
          {open && (
            <p className="text-sm text-gray-700">
              The handoff is hidden while this check is open. It covers {check.budget} points.
            </p>
          )}
          {missed ? (
            <>
              <StepHeading>Not correct</StepHeading>
              <p>The handoff says:</p>
              <blockquote className="border-l-4 border-gray-400 pl-4 font-medium">
                {missed.sourceLine ?? 'No source line was given.'}
              </blockquote>
              <Button onClick={() => setMissed(null)}>Continue</Button>
            </>
          ) : open && check.question ? (
            <QuestionForm
              key={check.question.id}
              question={check.question}
              number={check.asked}
              disabled={busy}
              onAnswer={(optionId) => void answer(check.question!.id, optionId)}
            />
          ) : (
            <Outcome check={check} />
          )}
        </div>

        {open ? (
          <div>
            <Button variant="secondary" disabled={busy} onClick={() => void readAgain()}>
              Read the handoff again
            </Button>
            <p className="mt-1 text-sm text-gray-700">
              This closes the check. It counts as a failed attempt if you have already missed a
              question, or have already closed two checks this way.
            </p>
          </div>
        ) : (
          <Link to={handoffPage} replace className="btn-secondary inline-block">
            {check.status === 'PASSED' ? 'Go to the handoff to accept' : 'Read the handoff again'}
          </Link>
        )}

        {check.status !== 'CONSUMED' && (
          <OverrideForm
            disabled={busy}
            onSubmit={(reason) =>
              write(async () => {
                await api.override(check.handoff_id, reason)
                addToast('Handoff accepted by override', 'success')
                navigate(handoffPage, { replace: true })
              })
            }
          />
        )}
      </div>
    </Layout>
  )
}
