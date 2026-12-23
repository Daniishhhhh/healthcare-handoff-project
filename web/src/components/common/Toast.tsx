import React from 'react'
import { X, AlertCircle, AlertTriangle, CheckCircle, Info } from 'lucide-react'
import type { Toast as ToastType } from '../../types'

const styles = {
  success: { colors: 'bg-green-100 text-green-800 border-green-300', icon: CheckCircle, name: 'Success' },
  error: { colors: 'bg-red-100 text-red-800 border-red-300', icon: AlertCircle, name: 'Error' },
  warning: { colors: 'bg-yellow-100 text-yellow-800 border-yellow-300', icon: AlertTriangle, name: 'Warning' },
  info: { colors: 'bg-blue-100 text-blue-800 border-blue-300', icon: Info, name: 'Note' },
}

export const ToastContainer: React.FC<{
  toasts: ToastType[]
  removeToast: (id: string) => void
}> = ({ toasts, removeToast }) => (
  <div role="status" aria-live="polite" className="fixed bottom-4 right-4 space-y-2 z-50">
    {toasts.map((toast) => {
      const { colors, icon: Icon, name } = styles[toast.type]
      return (
        <div
          key={toast.id}
          className={`border rounded-lg p-4 flex items-center justify-between gap-3 ${colors}`}
        >
          <div className="flex items-center gap-3">
            <Icon size={20} aria-hidden="true" />
            <span>
              <span className="sr-only">{name}: </span>
              {toast.message}
            </span>
          </div>
          <button
            type="button"
            onClick={() => removeToast(toast.id)}
            aria-label="Dismiss"
            className="hover:opacity-70"
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>
      )
    })}
  </div>
)
