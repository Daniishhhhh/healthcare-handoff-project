import React, { useCallback, useState } from 'react'
import { api } from '../../api/client'
import { useResource } from '../../hooks/useResource'
import type { Acknowledgement, Handoff, HandoffItem } from '../../types'
import { fieldLabel, findingKey, findingText } from '../../utils/findings'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Field } from '../common/Field'

const MIN_REASON = 5

interface SubmitPanelProps {
  handoff: Handoff
  items: HandoffItem[]
  disabled: boolean
  /** Resolves to the error to show, or '' on success. */
  onSubmit: (acknowledgements: Acknowledgement[], version: number) => Promise<string>
}

export const SubmitPanel: React.FC<SubmitPanelProps> = ({
  handoff,
  items,
  disabled,
  onSubmit,
}) => {
  const { id, content_version: content } = handoff
  const load = useCallback(async () => {
    // Run again whenever the clinical content changes.
    void content
    const result = await api.checkReadiness(id)
    // The version to submit is the one the findings are about.
    const { version } = await api.getHandoff(id)
    return { ...result, version }
  }, [id, content])
  const { data, error, isLoading, reload } = useResource(load)
  // Kept by code and field, so a reason survives a re-check of the same finding.
  const [reasons, setReasons] = useState<Record<string, string>>({})
  const [problem, setProblem] = useState('')

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!data) return
    const acknowledgements = data.warnings.map((w) => ({
      code: w.code,
      field: w.field,
      reason: (reasons[findingKey(w)] ?? '').trim(),
    }))
    if (acknowledgements.some((a) => a.reason.length < MIN_REASON)) {
      setProblem(`Give every warning a reason of at least ${MIN_REASON} characters.`)
      return
    }
    setProblem('')
    const failure = await onSubmit(acknowledgements, data.version)
    if (failure) {
      setProblem(failure)
      void reload()
    }
  }

  const label = (field: string) => fieldLabel(field, handoff.facts, items)

  return (
    <section aria-labelledby="submit-title" className="rounded-lg bg-white p-6 shadow">
      <h2 id="submit-title" className="mb-3 text-xl font-bold">
        Submit for review
      </h2>
      <form onSubmit={submit} className="space-y-4" noValidate>
        <p role="status">
          {isLoading
            ? 'Checking the draft...'
            : data &&
              `${data.blocks.length} problem(s) that stop submission, ${data.warnings.length} warning(s).`}
        </p>
        <ErrorMessage message={error} quiet />

        {data && data.blocks.length > 0 && (
          <div className="rounded-lg border-2 border-red-400 bg-red-50 p-4 text-red-900">
            <h3 className="mb-2 font-semibold">Cannot submit until these are fixed</h3>
            <ul className="list-disc space-y-1 pl-5 text-sm">
              {data.blocks.map((f) => (
                <li key={findingKey(f)}>
                  <strong>{label(f.field)}:</strong> {findingText(f)}
                </li>
              ))}
            </ul>
          </div>
        )}

        {data && data.warnings.length > 0 && (
          <div className="space-y-3 rounded-lg border-2 border-dashed border-yellow-500 bg-yellow-50 p-4">
            <h3 className="font-semibold">Warnings: give a reason for each to submit anyway</h3>
            {data.warnings.map((f) => (
              <Field
                key={findingKey(f)}
                label={`Reason for warning. ${label(f.field)}: ${findingText(f)}`}
              >
                {(props) => (
                  <textarea
                    {...props}
                    className="input-base bg-white"
                    rows={2}
                    maxLength={1000}
                    required
                    value={reasons[findingKey(f)] ?? ''}
                    onChange={(e) =>
                      setReasons((prev) => ({ ...prev, [findingKey(f)]: e.target.value }))
                    }
                  />
                )}
              </Field>
            ))}
          </div>
        )}

        <ErrorMessage message={problem} />
        <Button
          type="submit"
          className="w-full"
          disabled={disabled || isLoading || !data || data.blocks.length > 0}
        >
          Submit for review
        </Button>
      </form>
    </section>
  )
}
