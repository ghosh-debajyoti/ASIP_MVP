import { MediaItem } from '../types/media'

export interface ResolvedDriveSource {
  available: boolean
  url: string | null
  linkType: 'webview_link' | 'drive_file_id' | 'unavailable'
  reason?: string
}

const DRIVE_ID_REGEX = /^[A-Za-z0-9_-]{3,128}$/
const DRIVE_HOSTS = new Set(['drive.google.com', 'docs.google.com'])
const PLACEHOLDER_DRIVE_TOKENS = new Set([
  'x',
  'invalid',
  'missing',
  'unavailable',
  'none',
  'unknown',
  'null',
  'undefined',
])

export function isValidDriveFileId(driveId?: string | null): boolean {
  const clean = (driveId || '').trim()
  if (!clean || PLACEHOLDER_DRIVE_TOKENS.has(clean.toLowerCase())) {
    return false
  }
  return DRIVE_ID_REGEX.test(clean)
}

export function isValidGoogleDriveUrl(rawUrl?: string | null): boolean {
  if (!rawUrl) return false
  const cleaned = rawUrl.trim()
  if (!cleaned) return false
  const lower = cleaned.toLowerCase()
  if (lower.includes('example.invalid') || lower.includes('/file/d//view')) {
    return false
  }
  try {
    const parsed = new URL(cleaned)
    const host = parsed.hostname.toLowerCase()
    if ((parsed.protocol !== 'https:' && parsed.protocol !== 'http:') || !DRIVE_HOSTS.has(host)) {
      return false
    }
    const cleanPath = parsed.pathname.replace(/^\/+|\/+$/g, '')
    const segments = cleanPath.split('/').filter(Boolean).map(s => s.toLowerCase())
    if (segments.some(seg => PLACEHOLDER_DRIVE_TOKENS.has(seg))) {
      return false
    }
    const queryId = parsed.searchParams.get('id')
    if (queryId && PLACEHOLDER_DRIVE_TOKENS.has(queryId.trim().toLowerCase())) {
      return false
    }
    return Boolean(parsed.search || cleanPath)
  } catch {
    return false
  }
}

export function getOriginalDriveSource(item?: Partial<MediaItem> | null): ResolvedDriveSource {
  if (!item) {
    return {
      available: false,
      url: null,
      linkType: 'unavailable',
      reason: 'Original source unavailable',
    }
  }

  if (item.source_available === false) {
    return {
      available: false,
      url: null,
      linkType: 'unavailable',
      reason: 'Original source unavailable',
    }
  }

  const candidateUrl = (item.original_url || item.drive_url || '').trim()
  const provider = (item.source_provider || 'google_drive').trim()
  const driveId = (item.drive_file_id || '').trim()

  if (isValidGoogleDriveUrl(candidateUrl) && (!item.source_provider || provider === 'google_drive')) {
    return {
      available: true,
      url: candidateUrl,
      linkType: 'webview_link',
    }
  }

  if (!candidateUrl && isValidDriveFileId(driveId) && provider === 'google_drive') {
    return {
      available: true,
      url: `https://drive.google.com/file/d/${encodeURIComponent(driveId)}/view`,
      linkType: 'drive_file_id',
    }
  }

  return {
    available: false,
    url: null,
    linkType: 'unavailable',
    reason: 'Original source unavailable',
  }
}
