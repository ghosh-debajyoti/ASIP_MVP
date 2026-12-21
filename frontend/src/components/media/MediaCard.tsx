import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { MediaItem } from '../../types/media'
import { MediaRightsBadges, OriginalDriveLink } from './MediaRightsAndSource'
import { Badge } from '../ui/Badge'
import {
  Video,
  Image as ImageIcon,
  ImageOff,
  MapPin,
  Eye,
  Maximize2,
  CheckCircle2,
  Clock,
  Sparkles,
} from 'lucide-react'

interface MediaCardProps {
  item: MediaItem
  viewMode?: 'grid' | 'list'
  onPreview?: (item: MediaItem) => void
}

export const MediaCard: React.FC<MediaCardProps> = ({
  item,
  viewMode = 'grid',
  onPreview,
}) => {
  const [imgError, setImgError] = useState(false)
  const isVideo = item.media_type === 'video'
  const aiDescription = item.ai_wildlife_metadata?.description || item.description
  const categories = item.ai_categories || []
  const verifiedTags = item.verified_tags || []
  const aiSuggestedTags = item.ai_suggested_tags || []

  const TagAndCategorySummary =
    categories.length > 0 || verifiedTags.length > 0 || aiSuggestedTags.length > 0 ? (
      <div className="flex flex-wrap gap-1 pt-1">
        {categories.slice(0, 2).map(cat => (
          <span
            key={`cat-${cat.name}`}
            title="AI-generated category (requires human verification)"
            className="inline-flex items-center gap-1 text-[10px] font-medium px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 border border-slate-200"
          >
            <Sparkles className="w-2.5 h-2.5 text-cws-navy" />
            <span>AI category: {cat.name}</span>
            <span className="text-slate-400">{Math.round(cat.confidence * 100)}%</span>
          </span>
        ))}
        {verifiedTags.slice(0, 2).map(tag => (
          <span
            key={`vtag-${tag}`}
            title="Human-verified tag"
            className="inline-flex items-center gap-1 text-[10px] font-medium px-2 py-0.5 rounded-md bg-emerald-50 text-emerald-800 border border-emerald-200"
          >
            <CheckCircle2 className="w-2.5 h-2.5 text-emerald-600" />
            <span>{tag}</span>
          </span>
        ))}
        {aiSuggestedTags.slice(0, 2).map(tag => (
          <span
            key={`aitag-${tag}`}
            title="AI-suggested tag (unverified — awaiting human review)"
            className="inline-flex items-center gap-1 text-[10px] font-medium px-2 py-0.5 rounded-md bg-amber-50/70 text-amber-800 border border-dashed border-amber-300"
          >
            <Sparkles className="w-2.5 h-2.5 text-amber-600" />
            <span>AI suggested: {tag}</span>
          </span>
        ))}
      </div>
    ) : null

  const Thumbnail = (
    <div className="relative w-full h-full bg-slate-100 flex items-center justify-center overflow-hidden">
      {!imgError && item.thumbnail_url ? (
        <img
          src={item.thumbnail_url}
          alt={item.file_name}
          onError={() => setImgError(true)}
          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
          loading="lazy"
        />
      ) : (
        <div className="flex flex-col items-center gap-1.5 text-slate-400">
          <ImageOff className="w-6 h-6" />
          <span className="text-[11px]">Preview unavailable</span>
        </div>
      )}
    </div>
  )

  if (viewMode === 'list') {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-4 hover:shadow-card hover:border-slate-300 transition-all flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 group">
        <div className="flex items-center gap-4 flex-1 min-w-0">
          <div className="relative w-20 h-20 rounded-xl overflow-hidden bg-slate-100 shrink-0">
            {Thumbnail}
            {isVideo && (
              <span className="absolute bottom-1 right-1 bg-slate-900/80 text-white p-1 rounded">
                <Video className="w-3 h-3" />
              </span>
            )}
          </div>

          <div className="space-y-1 min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <h4 className="font-semibold text-slate-900 text-sm hover:underline truncate">
                <Link to={`/media/${item.id}`}>{item.species_common || item.file_name}</Link>
              </h4>
            </div>

            {TagAndCategorySummary}

            {aiDescription && (
              <p className="text-xs text-slate-600 line-clamp-1">{aiDescription}</p>
            )}

            <div className="flex items-center gap-3 text-xs text-slate-400 flex-wrap">
              <span className="flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5" />
                {item.location || 'Location not specified'}
              </span>
              <span>•</span>
              <span>{item.capture_date || 'Date unrecorded'}</span>
            </div>

            <MediaRightsBadges
              usageRightsStatus={item.usage_rights_status}
              externalUseStatus={item.external_use_status}
              rightsVerified={item.rights_verified}
              reviewStatus={item.review_status}
              className="flex items-center gap-1.5 flex-wrap pt-1"
            />
          </div>
        </div>

        <div className="flex items-center gap-2 self-end sm:self-center shrink-0 flex-wrap justify-end">
          <Badge
            variant={
              item.ai_analysis_status === 'completed'
                ? 'success'
                : item.ai_analysis_status === 'processing'
                ? 'info'
                : item.ai_analysis_status === 'failed'
                ? 'danger'
                : item.ai_analysis_status === 'uncertain'
                ? 'warning'
                : 'neutral'
            }
            size="sm"
          >
            AI: {item.ai_analysis_status.replace('_', ' ')}
          </Badge>
          {item.review_status === 'verified' ? (
            <Badge variant="success" size="sm" icon={<CheckCircle2 className="w-3 h-3" />}>
              Verified
            </Badge>
          ) : (
            <Badge variant="warning" size="sm" icon={<Clock className="w-3 h-3" />}>
              Pending Review
            </Badge>
          )}
          {onPreview && (
            <button
              type="button"
              onClick={() => onPreview(item)}
              className="p-1.5 rounded-lg border border-slate-200 text-slate-500 hover:text-slate-900 hover:bg-slate-50"
              title="Quick Preview"
            >
              <Maximize2 className="w-3.5 h-3.5" />
            </button>
          )}
          <OriginalDriveLink source={item} variant="button" />
          <Link
            to={`/media/${item.id}`}
            className="text-xs font-semibold text-slate-800 hover:text-cws-navy px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 transition-colors"
          >
            Inspect
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden hover:shadow-card hover:border-slate-300 transition-all duration-200 flex flex-col group">
      <div className="relative aspect-4/3 w-full bg-slate-100 overflow-hidden">
        {Thumbnail}

        <div className="absolute top-2.5 left-2.5 flex items-center gap-1 bg-slate-900/75 backdrop-blur-xs text-white text-[11px] font-medium px-2 py-0.5 rounded-md">
          {isVideo ? (
            <>
              <Video className="w-3 h-3 text-amber-300" />
              <span>Video</span>
            </>
          ) : (
            <>
              <ImageIcon className="w-3 h-3 text-emerald-300" />
              <span>Image</span>
            </>
          )}
        </div>

        <div className="absolute top-2.5 right-2.5">
          {item.review_status === 'verified' ? (
            <span className="bg-emerald-600/90 text-white text-[10px] font-semibold px-2 py-0.5 rounded-full backdrop-blur-xs inline-flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" /> Verified
            </span>
          ) : (
            <span className="bg-amber-600/90 text-white text-[10px] font-semibold px-2 py-0.5 rounded-full backdrop-blur-xs inline-flex items-center gap-1">
              <Clock className="w-3 h-3" /> Pending
            </span>
          )}
        </div>

        {onPreview && (
          <button
            type="button"
            onClick={() => onPreview(item)}
            className="opacity-0 group-hover:opacity-100 focus:opacity-100 transition-opacity absolute bottom-2.5 right-2.5 bg-white/95 text-slate-800 hover:text-slate-950 px-2.5 py-1 rounded-lg text-[11px] font-semibold shadow-sm inline-flex items-center gap-1"
          >
            <Maximize2 className="w-3 h-3" />
            <span>Preview</span>
          </button>
        )}
      </div>

      <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
        <div className="space-y-1.5">
          <h4 className="font-semibold text-slate-900 text-sm line-clamp-1">
            <Link to={`/media/${item.id}`} className="hover:underline">
              {item.species_common || item.file_name}
            </Link>
          </h4>

          {aiDescription ? (
            <p className="text-xs text-slate-600 line-clamp-2 leading-relaxed">{aiDescription}</p>
          ) : (
            <p className="text-xs text-slate-400 italic">No description recorded</p>
          )}

          {TagAndCategorySummary}
        </div>

        <div className="space-y-2 pt-2.5 border-t border-slate-100">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="flex items-center gap-1 truncate max-w-[165px]" title={item.location || ''}>
              <MapPin className="w-3.5 h-3.5 shrink-0 text-slate-400" />
              <span className="truncate">{item.location || 'Location unrecorded'}</span>
            </span>
            <span className="shrink-0">{item.capture_date?.substring(0, 10) || 'Unrecorded'}</span>
          </div>

          <div className="space-y-2 pt-0.5">
            <div className="flex items-center gap-1.5 flex-wrap">
              <Badge
                variant={
                  item.ai_analysis_status === 'completed'
                    ? 'success'
                    : item.ai_analysis_status === 'processing'
                    ? 'info'
                    : item.ai_analysis_status === 'failed'
                    ? 'danger'
                    : item.ai_analysis_status === 'uncertain'
                    ? 'warning'
                    : 'neutral'
                }
                size="sm"
              >
                AI: {item.ai_analysis_status.replace('_', ' ')}
              </Badge>
              <MediaRightsBadges
                usageRightsStatus={item.usage_rights_status}
                externalUseStatus={item.external_use_status}
                rightsVerified={item.rights_verified}
                reviewStatus={item.review_status}
              />
            </div>

            <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-100 flex-wrap">
              <OriginalDriveLink source={item} variant="inline" />

              <Link
                to={`/media/${item.id}`}
                className="inline-flex items-center gap-1 text-xs font-semibold text-slate-800 hover:text-cws-navy bg-slate-50 hover:bg-slate-100 px-2.5 py-1 rounded-lg border border-slate-200 transition-colors ml-auto"
              >
                <Eye className="w-3.5 h-3.5" />
                <span>Details</span>
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
