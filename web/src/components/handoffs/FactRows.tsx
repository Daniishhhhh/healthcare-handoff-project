import React, { useEffect, useRef, useState } from 'react'
import { newRow, type Column, type Row } from '../../utils/facts'
import { Button } from '../common/Button'
import { Field } from '../common/Field'

interface FactRowsProps {
  /** Plural heading, e.g. "Medications". */
  title: string
  /** Singular, e.g. "Medication": names each row and its buttons. */
  noun: string
  columns: Column[]
  rows: Row[]
  onChange: (rows: Row[]) => void
}

export const FactRows: React.FC<FactRowsProps> = ({ title, noun, columns, rows, onChange }) => {
  const list = useRef<HTMLDivElement>(null)
  const add = useRef<HTMLDivElement>(null)
  // Where to put focus after a row is added or removed.
  const [focus, setFocus] = useState<{ row: number } | null>(null)

  useEffect(() => {
    if (!focus) return
    const row = list.current?.querySelectorAll('fieldset')[focus.row]
    const target = row
      ? row.querySelector<HTMLElement>('input, select')
      : add.current?.querySelector('button')
    target?.focus()
  }, [focus])

  const set = (key: number, name: string, value: string) =>
    onChange(
      rows.map((r) => (r.key === key ? { key, values: { ...r.values, [name]: value } } : r)),
    )

  return (
    <section aria-label={title} className="space-y-3">
      <h2 className="text-lg font-semibold">{title}</h2>
      <div ref={list} className="space-y-3">
        {rows.map((row, index) => (
          <fieldset key={row.key} className="rounded-lg border border-gray-300 p-3">
            <legend className="px-1 font-medium">
              {noun} {index + 1}
            </legend>
            <div className="grid gap-3 sm:grid-cols-2">
              {columns.map((column) => (
                <Field
                  key={column.name}
                  label={`${column.label}${column.required ? ' *' : ''}`}
                >
                  {(props) =>
                    column.options ? (
                      <select
                        {...props}
                        className="input-base"
                        required={column.required}
                        value={row.values[column.name] ?? ''}
                        onChange={(e) => set(row.key, column.name, e.target.value)}
                      >
                        {column.options.map(([value, label]) => (
                          <option key={value} value={value}>
                            {label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <input
                        {...props}
                        className="input-base"
                        required={column.required}
                        value={row.values[column.name] ?? ''}
                        onChange={(e) => set(row.key, column.name, e.target.value)}
                      />
                    )
                  }
                </Field>
              ))}
            </div>
            <Button
              variant="secondary"
              size="sm"
              className="mt-3"
              onClick={() => {
                onChange(rows.filter((r) => r.key !== row.key))
                setFocus({ row: index })
              }}
            >
              Remove {noun.toLowerCase()} {index + 1}
            </Button>
          </fieldset>
        ))}
      </div>
      <div ref={add}>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => {
            onChange([...rows, newRow()])
            setFocus({ row: rows.length })
          }}
        >
          Add {noun.toLowerCase()}
        </Button>
      </div>
    </section>
  )
}
