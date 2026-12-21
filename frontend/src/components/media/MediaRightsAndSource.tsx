import React from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react'
import { MediaItem } from '../../types/media'
import { getOriginalDriveSource } from '../../utils/driveSource'
import { getExternalUseDisplayMeta, getRightsDisplayMeta } from '../../utils/rights'
import { Badge } from '../ui/Badge'

interface MediaRightsBadgesProps {
  usageRightsStatus?: string | null
  externalUseStatus?: string | null
  rightsVerified?: boolean
  reviewStatus?: string | null
  alwaysShowExternalBadge?: boolean
  className?: string
}

export const MediaRightsBadges: React.FC<MediaRightsBadgesProps> = ({
  usageRightsStatus,
  externalUseStatus,
  rightsVerified,
  reviewStatus,
  alwaysShowExternalBadge = false,
  className = 'flex items-center gap-1.5 flex-wrap',
}) => {
  const rightsMeta = getRightsDisplayMeta(usageRightsStatus, rightsVerified)
  const externalMeta = getExternalUseDisplayMeta(
    usageRightsStatus,
    externalUseStatus,
    rightsVerified,
    reviewStatus
  )

  const renderRightsIcon = () => {
    if (rightsMeta.status === 'cleared') return <ShieldCheck className="w-3 h-3" />
    if (rightsMeta.status === 'restricted') return <ShieldAlert className="w-3 h-3" />
    if (rightsMeta.status === 'pending_verification') return <Clock className="w-3 h-3" />
    return <AlertTriangle className="w-3 h-3" />
  }

  return (
    <div className={className}>
      <Badge
        variant={rightsMeta.badgeVariant}
        size="sm"
        icon={renderRightsIcon()}
        title={rightsMeta.summary}
      >
        {rightsMeta.label}
      </Badge>
      {(alwaysShowExternalBadge || externalMeta.showSeparateBadge) && (
        <Badge
          variant={externalMeta.badgeVariant}
          size="sm"
          icon={
            externalMeta.status === 'approved' ? (
              <CheckCircle2 className="w-3 h-3" />
            ) : externalMeta.status === 'blocked' ? (
              <ShieldAlert className="w-3 h-3" />
            ) : (
              <Clock className="w-3 h-3" />
            )
          }
        >
          {externalMeta.label}
        </Badge>
      )}
    </div>
  )
}

interface OriginalDriveLinkProps {
  source?: Partial<MediaItem> | null
  variant?: 'button' | 'inline' | 'solid'
  stopPropagation?: boolean
  className?: string
}

export const OriginalDriveLink: React.FC<OriginalDriveLinkProps> = ({
  source,
  variant = 'inline',
  stopPropagation = false,
  className = '',
}) => {
  const resolved = getOriginalDriveSource(source)

  const handleStop = stopPropagation
    ? (e: React.MouseEvent) => {
        e.stopPropagation()
      }
    : undefined

  if (resolved.available && resolved.url) {
    const linkStyles =
      variant === 'solid'
        ? 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800 transition-colors'
        : variant === 'button'
        ? 'inline-flex items-center gap-1 text-xs font-medium text-slate-700 hover:text-cws-navy px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 transition-colors'
        : 'inline-flex items-center gap-1 text-xs font-medium text-cws-navy hover:underline'

    return (
      <a
        href={resolved.url}
        target="_blank"
        rel="noopener noreferrer"
        onClick={handleStop}
        title="Open Original in Google Drive"
        className={`${linkStyles} ${className}`.trim()}
      >
        <ExternalLink className="w-3.5 h-3.5 shrink-0" />
        <span>Open Original in Google Drive</span>
      </a>
    )
  }

  const unavailableStyles =
    variant === 'solid' || variant === 'button'
      ? 'inline-flex items-center gap-1 text-[11px] font-medium text-slate-500 px-2.5 py-1.5 rounded-lg bg-slate-50 border border-slate-200 cursor-not-allowed'
      : 'inline-flex items-center gap-1 text-[11px] font-medium text-amber-700'

  return (
    <span
      title={resolved.reason || 'Original source unavailable'}
      onClick={handleStop}
      className={`${unavailableStyles} ${className}`.trim()}
    >
      <AlertTriangle className="w-3.5 h-3.5 text-amber-500 shrink-0" />
      <span>Original source unavailable</span>
    </span>
  )
}
