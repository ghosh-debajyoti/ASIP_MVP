import React, { useEffect, useState } from 'react'
import { ImageOff, RefreshCw } from 'lucide-react'
import { MediaItem } from '../../types/media'
import { fetchAuthenticatedMediaBlob } from '../../services/api'

export type AuthenticatedMediaImageSource = Pick<
  Partial<MediaItem>,
  | 'id'
  | 'drive_file_id'
  | 'source_provider'
  | 'thumbnail_url'
  | 'preview_url'
  | 'thumbnail_endpoint'
  | 'preview_endpoint'
  | 'file_name'
>

interface AuthenticatedMediaImageProps {
  item: AuthenticatedMediaImageSource
  variant?: 'thumbnail' | 'preview'
  alt: string
  className?: string
  priority?: 'hero' | 'lazy'
  compact?: boolean
}

export function resolveMediaPreviewEndpoint(
  item: AuthenticatedMediaImageSource,
  variant: 'thumbnail' | 'preview' = 'thumbnail'
): string | null {
  const explicit = variant === 'preview' ? item.preview_endpoint : item.thumbnail_endpoint
  if (explicit && explicit.trim()) {
    return explicit.trim()
  }
  if (item.id && item.id.trim()) {
    return `/api/media/${encodeURIComponent(item.id.trim())}/content?variant=${variant}`
  }
  return null
}

function isEphemeralGoogleStorageUrl(url?: string | null): boolean {
  const clean = (url || '').trim().toLowerCase()
  return clean.includes('googleusercontent.com/drive-storage/')
}

export const AuthenticatedMediaImage: React.FC<AuthenticatedMediaImageProps> = ({
  item,
  variant = 'thumbnail',
  alt,
  className = 'w-full h-full object-cover',
  priority = 'lazy',
  compact = false,
}) => {
  const endpoint = resolveMediaPreviewEndpoint(item, variant)
  const rawFallbackUrl =
    (variant === 'preview'
      ? item.preview_url || item.thumbnail_url
      : item.thumbnail_url || item.preview_url) || ''

  const [attempt, setAttempt] = useState(0)
  const initialSsrUrl =
    typeof window === 'undefined' && rawFallbackUrl && !isEphemeralGoogleStorageUrl(rawFallbackUrl)
      ? rawFallbackUrl
      : null
  const [status, setStatus] = useState<'loading' | 'loaded' | 'error'>(() =>
    initialSsrUrl ? 'loaded' : endpoint || rawFallbackUrl ? 'loading' : 'error'
  )
  const [srcUrl, setSrcUrl] = useState<string | null>(() => initialSsrUrl)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    let createdBlobUrl: string | null = null
    const controller = new AbortController()

    async function loadImage() {
      if (!endpoint && !rawFallbackUrl) {
        if (active) {
          setSrcUrl(null)
          setErrorMsg('No accessible image source recorded.')
          setStatus('error')
        }
        return
      }

      if (active) {
        setStatus('loading')
        setErrorMsg(null)
      }

      if (endpoint) {
        try {
          const { objectUrl } = await fetchAuthenticatedMediaBlob(endpoint, controller.signal)
          if (!active) {
            URL.revokeObjectURL(objectUrl)
            return
          }
          createdBlobUrl = objectUrl
          setSrcUrl(objectUrl)
          setStatus('loaded')
          return
        } catch (err: any) {
          if (controller.signal.aborted || !active) {
            return
          }
          if (
            rawFallbackUrl &&
            rawFallbackUrl.startsWith('http') &&
            !isEphemeralGoogleStorageUrl(rawFallbackUrl) &&
            item.source_provider !== 'google_drive'
          ) {
            setSrcUrl(rawFallbackUrl)
            setStatus('loaded')
            return
          }
          setSrcUrl(null)
          setErrorMsg(err?.message || 'Unable to load image preview from Drive.')
          setStatus('error')
          return
        }
      }

      if (active) {
        if (isEphemeralGoogleStorageUrl(rawFallbackUrl)) {
          setSrcUrl(null)
          setErrorMsg('Google Drive thumbnail URL expired.')
          setStatus('error')
        } else {
          setSrcUrl(rawFallbackUrl)
          setStatus('loaded')
        }
      }
    }

    loadImage()

    return () => {
      active = false
      controller.abort()
      if (createdBlobUrl) {
        URL.revokeObjectURL(createdBlobUrl)
      }
    }
  }, [endpoint, rawFallbackUrl, item.source_provider, attempt])

  const handleRetry = (e: React.MouseEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setAttempt(prev => prev + 1)
  }

  if (status === 'loading') {
    return (
      <div
        className="w-full h-full flex flex-col items-center justify-center gap-1.5 bg-slate-100 text-slate-400"
        role="status"
        aria-busy="true"
      >
        <progress
          aria-label="Loading image preview"
          className={compact ? 'cws-media-spinner cws-media-spinner-sm' : 'cws-media-spinner'}
        />
        {!compact && <span className="text-[11px] font-medium text-slate-500">Loading preview...</span>}
      </div>
    )
  }

  if (status === 'error' || !srcUrl) {
    if (compact) {
      return (
        <button
          type="button"
          onClick={handleRetry}
          title={`${errorMsg || 'Preview unavailable'} — Click to retry`}
          aria-label="Retry loading image preview"
          className="w-full h-full flex items-center justify-center bg-rose-50 text-rose-600 hover:bg-rose-100 transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      )
    }

    return (
      <div className="w-full h-full flex flex-col items-center justify-center gap-2 p-3 text-center bg-slate-100 text-slate-500">
        <ImageOff className="w-6 h-6 text-slate-400 shrink-0" />
        <span className="text-[11px] text-slate-600 line-clamp-2 max-w-[220px]">
          {errorMsg || 'Preview unavailable'}
        </span>
        <button
          type="button"
          onClick={handleRetry}
          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-[11px] font-semibold text-cws-navy hover:bg-slate-50 shadow-2xs transition-colors"
        >
          <RefreshCw className="w-3 h-3" />
          <span>Retry</span>
        </button>
      </div>
    )
  }

  const priorityProps: Record<string, any> =
    priority === 'hero'
      ? { fetchpriority: 'high' }
      : { loading: 'lazy' }

  return (
    <img
      src={srcUrl}
      alt={alt}
      decoding="async"
      onError={() => {
        setSrcUrl(null)
        setErrorMsg('Browser could not decode the image response.')
        setStatus('error')
      }}
      className={className}
      {...priorityProps}
    />
  )
}
