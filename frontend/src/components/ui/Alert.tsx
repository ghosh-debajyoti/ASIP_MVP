import React from 'react'
import { cn } from '../../utils/cn'
import { AlertCircle, AlertTriangle, CheckCircle, Info } from 'lucide-react'

export type AlertVariant = 'info' | 'warning' | 'success' | 'error'

interface AlertProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: AlertVariant
  title?: string
  children: React.ReactNode
}

export const Alert: React.FC<AlertProps> = ({
  variant = 'info',
  title,
  children,
  className,
  ...props
}) => {
  const variantConfig = {
    info: {
      container: 'bg-cws-navy-50/70 border-cws-navy-200 text-cws-navy-900',
      icon: <Info className="w-5 h-5 text-cws-navy shrink-0" />,
    },
    warning: {
      container: 'bg-amber-50/80 border-amber-200 text-amber-900',
      icon: <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0" />,
    },
    success: {
      container: 'bg-emerald-50/80 border-emerald-200 text-emerald-900',
      icon: <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0" />,
    },
    error: {
      container: 'bg-rose-50/80 border-rose-200 text-rose-900',
      icon: <AlertCircle className="w-5 h-5 text-rose-600 shrink-0" />,
    },
  }

  const { container, icon } = variantConfig[variant]

  return (
    <div
      role="alert"
      className={cn('rounded-xl border p-4 flex gap-3.5 items-start', container, className)}
      {...props}
    >
      <div className="mt-0.5">{icon}</div>
      <div className="space-y-0.5 text-sm leading-relaxed">
        {title && <h5 className="font-semibold text-cws-text-primary">{title}</h5>}
        <div className="text-cws-text-secondary">{children}</div>
      </div>
    </div>
  )
}
