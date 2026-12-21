import { UsageRightsStatus } from '../types/media'

export type CanonicalRightsStatus =
  | 'cleared'
  | 'restricted'
  | 'unclear'
  | 'unknown'
  | 'pending_verification'

export function normalizeRightsStatus(
  status?: string | null,
  rightsVerified?: boolean
): CanonicalRightsStatus {
  const clean = (status || 'unknown').trim().toLowerCase()
  if (clean === 'cleared') {
    return rightsVerified === false ? 'pending_verification' : 'cleared'
  }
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

export interface ExternalUseDisplayMeta {
  status: 'approved' | 'not_approved' | 'blocked'
  label: string
  badgeVariant: 'success' | 'info' | 'danger'
  showSeparateBadge: boolean
}

const RIGHTS_META_MAP: Record<CanonicalRightsStatus, Omit<RightsDisplayMeta, 'status'>> = {
  cleared: {
    label: 'Rights cleared',
    shortLabel: 'Rights cleared',
    badgeVariant: 'success',
    summary: 'Rights verified. Eligible for external use once human content review and external-use approval are recorded.',
  },
  restricted: {
    label: 'Restricted – external use prohibited',
    shortLabel: 'Restricted – external use prohibited',
    badgeVariant: 'danger',
    summary: 'Documented usage restrictions apply. External use is prohibited.',
  },
  unclear: {
    label: 'Rights unclear – verification required',
    shortLabel: 'Rights unclear – verification required',
    badgeVariant: 'warning',
    summary: 'Rights information is ambiguous or contradictory. Verification is required and external use is blocked.',
  },
  unknown: {
    label: 'Usage rights not recorded',
    shortLabel: 'Usage rights not recorded',
    badgeVariant: 'warning',
    summary: 'No verified usage-rights information is recorded. External use is blocked.',
  },
  pending_verification: {
    label: 'Pending human verification',
    shortLabel: 'Pending human verification',
    badgeVariant: 'info',
    summary: 'Rights information has been submitted and is awaiting authorized human verification. External use is blocked.',
  },
}

export function getRightsDisplayMeta(
  status?: string | null,
  rightsVerified?: boolean
): RightsDisplayMeta {
  const normalized = normalizeRightsStatus(status, rightsVerified)
  return {
    status: normalized,
    ...RIGHTS_META_MAP[normalized],
  }
}

export function getExternalUseDisplayMeta(
  rightsStatus?: string | null,
  externalUseStatus?: string | null,
  rightsVerified?: boolean,
  reviewStatus?: string | null
): ExternalUseDisplayMeta {
  const normalizedRights = normalizeRightsStatus(rightsStatus, rightsVerified)
  const cleanExternal = (externalUseStatus || '').trim().toLowerCase()
  const reviewOk =
    reviewStatus === undefined || reviewStatus === null || reviewStatus.trim().toLowerCase() === 'verified'

  if (normalizedRights !== 'cleared') {
    return {
      status: 'blocked',
      label: 'External use blocked',
      badgeVariant: 'danger',
      showSeparateBadge: false,
    }
  }

  if (cleanExternal === 'approved' && reviewOk) {
    return {
      status: 'approved',
      label: 'External use approved',
      badgeVariant: 'success',
      showSeparateBadge: true,
    }
  }

  return {
    status: 'not_approved',
    label: 'External-use approval required',
    badgeVariant: 'info',
    showSeparateBadge: true,
  }
}
