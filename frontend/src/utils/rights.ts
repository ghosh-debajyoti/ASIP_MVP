import { UsageRightsStatus } from '../types/media'

export type CanonicalRightsStatus =
  | 'cleared'
  | 'restricted'
  | 'unclear'
  | 'unknown'
  | 'pending_verification'

export function normalizeRightsStatus(status?: string | null): CanonicalRightsStatus {
  const clean = (status || 'unknown').trim().toLowerCase()
  if (clean === 'cleared') return 'cleared'
  if (clean === 'restricted') return 'restricted'
  if (clean === 'unclear') return 'unclear'
  if (clean === 'pending_verification' || clean === 'known') return 'pending_verification'
  return 'unknown'
}

export interface RightsDisplayMeta {
  status: CanonicalRightsStatus
  label: string
  shortLabel: string
  badgeVariant: 'success' | 'danger' | 'warning' | 'info' | 'neutral'
  summary: string
}

const RIGHTS_META_MAP: Record<CanonicalRightsStatus, Omit<RightsDisplayMeta, 'status'>> = {
  cleared: {
    label: 'Cleared',
    shortLabel: 'Rights: Cleared',
    badgeVariant: 'success',
    summary: 'Rights verified. Eligible for external use once human content review is also verified.',
  },
  restricted: {
    label: 'Restricted',
    shortLabel: 'Rights: Restricted',
    badgeVariant: 'danger',
    summary: 'Documented usage restrictions apply. External use is blocked.',
  },
  unclear: {
    label: 'Unclear',
    shortLabel: 'Rights: Unclear',
    badgeVariant: 'warning',
    summary: 'Rights information is ambiguous or contradictory. External use is blocked.',
  },
  unknown: {
    label: 'Unknown',
    shortLabel: 'Rights: Unknown',
    badgeVariant: 'warning',
    summary: 'No verified usage-rights information is available. External use is blocked.',
  },
  pending_verification: {
    label: 'Pending Verification',
    shortLabel: 'Rights: Pending',
    badgeVariant: 'info',
    summary: 'Rights information supplied and awaiting authorized reviewer verification. External use is blocked.',
  },
}

export function getRightsDisplayMeta(status?: string | null): RightsDisplayMeta {
  const normalized = normalizeRightsStatus(status)
  return {
    status: normalized,
    ...RIGHTS_META_MAP[normalized],
  }
}
