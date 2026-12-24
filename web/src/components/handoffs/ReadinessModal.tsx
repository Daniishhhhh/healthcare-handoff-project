import React, { useCallback } from 'react'
import { AlertCircle, CheckCircle, AlertTriangle } from 'lucide-react'
import { api } from '../../api/client'
import { useResource } from '../../hooks/useResource'
import type { Finding } from '../../types'
import { Button } from '../common/Button'
import { ErrorMessage } from '../common/ErrorMessage'
import { Modal } from '../common/Modal'

interface ReadinessModalProps {
  handoffId: string
  onClose: () => void
}

const Findings: React.FC<{ title: string; findings: Finding[]; className: string }> = ({
  title,
  findings,
  className,
}) =>
  findings.length === 0 ? null : (
    <div className={`border p-4 rounded-lg ${className}`}>
      <h3 className="font-semibold mb-2 flex items-center gap-2">
        <AlertTriangle size={20} aria-hidden="true" />
        {title}
      </h3>
      <ul className="space-y-1 list-disc pl-5 text-sm">
        {findings.map((finding, index) => (
          <li key={index}>{typeof finding === 'string' ? finding : finding.message}</li>
        ))}
      </ul>
    </div>
  )

export const ReadinessModal: React.FC<ReadinessModalProps> = ({ handoffId, onClose }) => {
  const load = useCallback(() => api.checkReadiness(handoffId), [handoffId])
  const { data, error, isLoading } = useResource(load)

  return (
    <Modal isOpen onClose={onClose} title="Readiness Check" size="lg">
      <div className="space-y-4">
        {isLoading && <p className="text-center py-4">Checking...</p>}
        <ErrorMessage message={error} />

        {data && (
          <>
            <p
              className={`flex items-center gap-2 p-4 rounded-lg text-lg font-semibold ${
                data.is_ready ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-800'
              }`}
            >
              {data.is_ready ? (
                <CheckCircle size={24} aria-hidden="true" />
              ) : (
                <AlertCircle size={24} aria-hidden="true" />
              )}
              {data.is_ready ? 'Ready' : 'Not ready'}
            </p>
            <Findings
              title="Issues to fix"
              findings={data.failures}
              className="bg-red-50 border-red-200 text-red-800"
            />
            <Findings
              title="Warnings"
              findings={data.warnings ?? []}
              className="bg-yellow-50 border-yellow-200 text-yellow-800"
            />
          </>
        )}

        <Button variant="secondary" onClick={onClose} className="w-full">
          Close
        </Button>
      </div>
    </Modal>
  )
}
