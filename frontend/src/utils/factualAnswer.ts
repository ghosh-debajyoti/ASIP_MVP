import { EvidenceSourceAttribution, EvidenceStatus, FactItem } from '../types/facts'
import { isValidGoogleDriveUrl } from './driveSource'

export interface EvidenceStatusDisplayMeta {
  status: EvidenceStatus
  label: string
  badgeVariant: 'success' | 'warning' | 'danger' | 'info' | 'neutral'
  alertVariant: 'info' | 'warning' | 'error'
}

const EVIDENCE_META_MAP: Record<EvidenceStatus, Omit<EvidenceStatusDisplayMeta, 'status'>> = {
  supported: {
    label: 'Verified Evidence',
    badgeVariant: 'success',
    alertVariant: 'info',
  },
  conflicting_evidence: {
    label: 'Conflicting Evidence',
    badgeVariant: 'danger',
    alertVariant: 'error',
  },
  insufficient_evidence: {
    label: 'Insufficient Evidence',
    badgeVariant: 'warning',
    alertVariant: 'warning',
  },
  source_inaccessible: {
    label: 'Source Inaccessible',
    badgeVariant: 'warning',
    alertVariant: 'warning',
  },
  no_evidence_found: {
    label: 'No Evidence Found',
    badgeVariant: 'neutral',
    alertVariant: 'warning',
  },
}

export function getEvidenceStatusMeta(status?: string | null): EvidenceStatusDisplayMeta {
  const clean = (status || 'no_evidence_found') as EvidenceStatus
  const mapped = EVIDENCE_META_MAP[clean] || EVIDENCE_META_MAP.no_evidence_found
  return {
    status: clean in EVIDENCE_META_MAP ? clean : 'no_evidence_found',
    ...mapped,
  }
}

/**
 * Formats an explicit source/modified/ingestion date string without ever
 * substituting an archive ingestion timestamp when a source date is absent.
 */
export function formatDistinctDate(rawDate?: string | null, unavailableLabel = 'Date unavailable'): string {
  const clean = (rawDate || '').trim()
  if (!clean) return unavailableLabel
  return clean.includes('T') ? clean.split('T', 1)[0] : clean
}

export function isValidSourceHttpUrl(rawUrl?: string | null): boolean {
  const clean = (rawUrl || '').trim()
  if (!clean) return false
  const lower = clean.toLowerCase()
  if (lower.includes('example.invalid') || lower.includes('/file/d//view')) return false
  if (isValidGoogleDriveUrl(clean)) return true
  try {
    const parsed = new URL(clean)
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') return false
    const host = parsed.hostname.toLowerCase()
    if (!host.includes('.') || host === 'localhost' || host === '127.0.0.1') return false
    if (host === 'drive.google.com' || host === 'docs.google.com') return false
    const cleanPath = parsed.pathname.replace(/^\/+|\/+$/g, '').toLowerCase()
    return !['x', 'invalid', 'missing', 'unavailable', 'none'].includes(cleanPath)
  } catch {
    return false
  }
}

export function resolveFactSourceLink(
  source: Pick<
    Partial<EvidenceSourceAttribution & FactItem>,
    'original_url' | 'source_url' | 'drive_file_id' | 'source_drive_file_id' | 'source_available'
  >
): { available: boolean; url: string | null; label: string } {
  if (source.source_available === false) {
    return { available: false, url: null, label: 'Original source unavailable' }
  }
  const explicitUrl = (source.original_url || source.source_url || '').trim()
  if (isValidSourceHttpUrl(explicitUrl)) {
    return { available: true, url: explicitUrl, label: explicitUrl }
  }
  const fid = (source.drive_file_id || source.source_drive_file_id || '').trim()
  if (!explicitUrl && fid && /^[A-Za-z0-9_-]{3,128}$/.test(fid) && !['x', 'invalid', 'missing'].includes(fid.toLowerCase())) {
    const driveUrl = `https://drive.google.com/file/d/${encodeURIComponent(fid)}/view`
    return { available: true, url: driveUrl, label: driveUrl }
  }
  return { available: false, url: null, label: 'Original source unavailable' }
}
