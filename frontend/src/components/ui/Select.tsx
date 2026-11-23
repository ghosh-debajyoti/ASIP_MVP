import React from 'react'
import { cn } from '../../utils/cn'

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string
  helperText?: string
  errorText?: string
  options: { value: string; label: string }[]
}

export const Select = React.forwardRef<HTMLSelectElement, SelectProps>(
  (
    {
      className,
      label,
      helperText,
      errorText,
      options,
      id,
      ...props
    },
    ref
  ) => {
    const selectId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined)

    return (
      <div className="w-full space-y-1.5">
        {label && (
          <label htmlFor={selectId} className="block text-xs font-semibold text-cws-text-primary tracking-wide">
            {label}
          </label>
        )}
        <select
          ref={ref}
          id={selectId}
          className={cn(
            'w-full rounded-lg border border-cws-border bg-white px-3 py-2 text-sm text-cws-text-primary shadow-subtle transition-colors focus:outline-none focus:ring-2 focus:ring-cws-navy-500 focus:border-cws-navy-500 disabled:bg-slate-50',
            errorText && 'border-rose-400 focus:ring-rose-400',
            className
          )}
          {...props}
        >
          {options.map(opt => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
        {errorText ? (
          <p className="text-xs text-rose-600 font-medium">{errorText}</p>
        ) : helperText ? (
          <p className="text-xs text-cws-text-muted">{helperText}</p>
        ) : null}
      </div>
    )
  }
)

Select.displayName = 'Select'
