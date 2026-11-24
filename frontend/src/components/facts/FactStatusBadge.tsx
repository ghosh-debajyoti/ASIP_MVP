import React from 'react'
import { FactStatus } from '../../types/facts'
import { ShieldCheck, Clock, AlertTriangle } from 'lucide-react'
import { Badge, BadgeVariant } from '../ui/Badge'

interface FactStatusBadgeProps {
  status: FactStatus
  size?: 'sm' | 'md'
}

export const FactStatusBadge: React.FC<FactStatusBadgeProps> = ({ status, size = 'md' }) => {
  const config: Record<
    FactStatus,
    { label: string; variant: BadgeVariant; icon: React.ReactNode }
  > = {
    approved: {
      label: 'Approved',
      variant: 'success',
      icon: <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />,
    },
    pending: {
      label: 'Pending Review',
      variant: 'warning',
      icon: <Clock className="w-3.5 h-3.5 text-amber-600" />,
    },
    outdated: {
      label: 'Outdated / Superseded',
      variant: 'neutral',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-slate-500" />,
    },
  }

  const current = config[status]

  return (
    <Badge variant={current.variant} size={size} icon={current.icon}>
      {current.label}
    </Badge>
  )
}
