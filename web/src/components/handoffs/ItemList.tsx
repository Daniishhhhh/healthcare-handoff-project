import React from 'react'
import { Plus } from 'lucide-react'
import type { HandoffItem, ItemStatus } from '../../types'
import { formatDateTime, ITEM_STATUS_LABELS, ITEM_TYPE_LABELS } from '../../utils/format'
import { Button } from '../common/Button'

interface ItemListProps {
  items: HandoffItem[]
  canAdd: boolean
  canUpdate: (assignedTo: string | null) => boolean
  disabled: boolean
  onAdd: () => void
  onStatusChange: (item: HandoffItem, status: ItemStatus) => void
}

export const ItemList: React.FC<ItemListProps> = ({
  items,
  canAdd,
  canUpdate,
  disabled,
  onAdd,
  onStatusChange,
}) => (
  <div className="space-y-4">
    <div className="flex items-center justify-between">
      <h2 className="text-lg font-semibold">Tasks ({items.length})</h2>
      {canAdd && (
        <Button size="sm" onClick={onAdd} disabled={disabled}>
          <Plus size={16} aria-hidden="true" /> Add Task
        </Button>
      )}
    </div>

    {items.length === 0 ? (
      <p className="text-gray-500 text-center py-4">No tasks yet</p>
    ) : (
      <ul className="space-y-2">
        {items.map((item) => (
          <li key={item.id} className="bg-gray-50 p-4 rounded-lg">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="flex-1">
                <h3 className="font-medium">{item.title}</h3>
                {item.description && (
                  <p className="text-sm text-gray-600 mt-1">{item.description}</p>
                )}
                <div className="flex flex-wrap gap-2 mt-2 text-xs text-gray-600">
                  <span className="badge-info">{ITEM_TYPE_LABELS[item.item_type]}</span>
                  <span>Assigned to {item.assigned_to_email ?? 'nobody'}</span>
                  {item.due_date && <span>Due: {formatDateTime(item.due_date)}</span>}
                </div>
              </div>
              {canUpdate(item.assigned_to) ? (
                <select
                  aria-label={`Status of ${item.title}`}
                  value={item.status}
                  disabled={disabled}
                  onChange={(e) => onStatusChange(item, e.target.value as ItemStatus)}
                  className="input-base w-auto! text-sm"
                >
                  {Object.entries(ITEM_STATUS_LABELS).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              ) : (
                <span
                  className={item.status === 'COMPLETED' ? 'badge-success' : 'badge-info'}
                >
                  {ITEM_STATUS_LABELS[item.status]}
                </span>
              )}
            </div>
          </li>
        ))}
      </ul>
    )}
  </div>
)
