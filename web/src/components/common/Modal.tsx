import React, { useEffect, useId, useRef, useState } from 'react'
import { X } from 'lucide-react'
import { BlockCloseContext } from '../../hooks/useBlockClose'
import { focusHeading } from '../../utils/focus'

interface ModalProps {
  isOpen: boolean
  onClose: () => void
  title: string
  children: React.ReactNode
  size?: 'sm' | 'md' | 'lg'
}

const sizes = {
  sm: 'max-w-sm',
  md: 'max-w-md',
  lg: 'max-w-lg',
}

// A native modal <dialog> keeps focus inside and makes the page behind inert.
const Dialog: React.FC<Omit<ModalProps, 'isOpen'>> = ({
  onClose,
  title,
  children,
  size = 'md',
}) => {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const [blocked, setBlocked] = useState(false)

  useEffect(() => {
    const dialog = ref.current!
    const opener = document.activeElement as HTMLElement | null
    dialog.showModal()
    dialog.querySelector<HTMLElement>('input, select, textarea')?.focus()
    return () => {
      dialog.close()
      // After the redraw: the opener may be enabled again only then, or be gone.
      setTimeout(() => {
        if (opener?.isConnected && !opener.matches(':disabled')) opener.focus()
        else if (document.activeElement === document.body) {
          focusHeading(document.querySelector('main'))
        }
      })
    }
  }, [])

  return (
    <dialog
      ref={ref}
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      // Escape
      onCancel={(event) => {
        event.preventDefault()
        if (!blocked) onClose()
      }}
      // Some browsers close on a second Escape regardless.
      onClose={() => {
        if (ref.current?.open) return
        if (blocked) ref.current?.showModal()
        else onClose()
      }}
      className={`m-auto w-[calc(100%-2rem)] ${sizes[size]} max-h-[90vh] overflow-y-auto rounded-lg bg-white shadow-lg backdrop:bg-black/50`}
    >
      <div className="flex items-center justify-between p-6 border-b">
        <h2 id={titleId} className="text-xl font-bold">
          {title}
        </h2>
        <button
          type="button"
          onClick={onClose}
          disabled={blocked}
          aria-label="Close"
          className="text-gray-500 hover:text-gray-700 disabled:opacity-40"
        >
          <X size={24} aria-hidden="true" />
        </button>
      </div>
      <div className="p-6">
        <BlockCloseContext.Provider value={setBlocked}>{children}</BlockCloseContext.Provider>
      </div>
    </dialog>
  )
}

export const Modal: React.FC<ModalProps> = ({ isOpen, ...props }) =>
  isOpen ? <Dialog {...props} /> : null
