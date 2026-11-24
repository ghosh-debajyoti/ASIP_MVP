import React from 'react'
import { Link } from 'react-router-dom'
import {
  ExternalLink,
  Video,
  Image,
  MapPin,
  Eye,
  CheckCircle2,
  Clock,
  Heart,
  HardDrive,
  Cloud,
  Sparkles,
  Sliders,
} from 'lucide-react'
import { MediaItem } from '../../types/media'
import { Badge } from '../ui/Badge'

interface MediaCardProps {
  item: MediaItem
  viewMode?: 'grid' | 'masonry' | 'list'
  isSelected?: boolean
  onToggleSelect?: () => void
  onToggleFavourite?: () => void
  onOpenPreview?: () => void
}

export const MediaCard: React.FC<MediaCardProps> = ({
  item,
  viewMode = 'grid',
  isSelected = false,
  onToggleSelect,
  onToggleFavourite,
  onOpenPreview,
}) => {
  const isVideo = item.media_type === 'video'
  const confidencePercent = item.ai_confidence ? Math.round(item.ai_confidence * 100) : 95
  const primaryCategory = item.categories && item.categories.length > 0 ? item.categories[0] : 'Nature & Wildlife'

  // List View
  if (viewMode === 'list') {
    return (
      <div
        className={`bg-white rounded-xl border p-4 transition-all flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 group ${
          isSelected ? 'border-indigo-500 bg-indigo-50/20 shadow-xs' : 'border-slate-200 hover:border-indigo-300 hover:shadow-xs'
        }`}
      >
        <div className="flex items-center gap-3.5 flex-1 min-w-0">
          {/* Selection Checkbox */}
          {onToggleSelect && (
            <input
              type="checkbox"
              checked={isSelected}
              onChange={onToggleSelect}
              className="w-4 h-4 rounded text-indigo-600 border-slate-300 focus:ring-indigo-500 cursor-pointer shrink-0"
            />
          )}

          {/* Thumbnail */}
          <div
            onClick={onOpenPreview}
            className="relative w-20 h-20 rounded-lg overflow-hidden bg-slate-100 shrink-0 cursor-pointer"
          >
            {item.thumbnail_url || item.drive_thumbnail_link ? (
              <img
                src={item.thumbnail_url || item.drive_thumbnail_link}
                alt={item.file_name}
                className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                loading="lazy"
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-slate-400">
                <Image className="w-6 h-6" />
              </div>
            )}
            {isVideo && (
              <span className="absolute bottom-1 right-1 bg-slate-900/80 text-white p-1 rounded">
                <Video className="w-3 h-3" />
              </span>
            )}
          </div>

          <div className="space-y-1 min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <h4
                onClick={onOpenPreview}
                className="font-bold text-slate-900 text-sm hover:text-indigo-600 cursor-pointer truncate"
              >
                {item.file_name}
              </h4>

              {/* Category Badge */}
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
                {primaryCategory} ({confidencePercent}%)
              </span>

              {/* Cloud Source Badge */}
              <span className="text-[10px] text-slate-500 flex items-center gap-1">
                {item.storage_source === 'box' ? (
                  <><Cloud className="w-3 h-3 text-sky-500" /> Box</>
                ) : (
                  <><HardDrive className="w-3 h-3 text-blue-500" /> Google Drive</>
                )}
              </span>
            </div>

            <p className="text-xs text-slate-500 truncate max-w-lg">
              {item.ai_description || item.description || 'Visual classification indexed.'}
            </p>

            <div className="flex items-center gap-2 text-[11px] text-slate-400 flex-wrap">
              <span>{item.capture_date || 'Date not recorded'}</span>
              {item.detected_objects && item.detected_objects.length > 0 && (
                <>
                  <span>•</span>
                  <span>Objects: {item.detected_objects.slice(0, 3).join(', ')}</span>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Right Actions */}
        <div className="flex items-center gap-2 shrink-0">
          {onToggleFavourite && (
            <button
              onClick={onToggleFavourite}
              className={`p-1.5 rounded-lg border transition-colors ${
                item.is_favourite
                  ? 'bg-rose-50 border-rose-200 text-rose-600'
                  : 'bg-white border-slate-200 text-slate-400 hover:text-rose-500 hover:bg-slate-50'
              }`}
              title={item.is_favourite ? 'Remove from favourites' : 'Mark as favourite'}
            >
              <Heart className={`w-4 h-4 ${item.is_favourite ? 'fill-current' : ''}`} />
            </button>
          )}

          <button
            onClick={onOpenPreview}
            className="text-xs font-semibold text-slate-700 hover:text-indigo-600 px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 hover:bg-slate-100 transition-colors flex items-center gap-1.5"
          >
            <Sliders className="w-3.5 h-3.5" />
            <span>Classify</span>
          </button>

          <a
            href={item.drive_url}
            target="_blank"
            rel="noopener noreferrer"
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-800 hover:bg-slate-100 transition-colors"
            title="Open Original Cloud File"
          >
            <ExternalLink className="w-4 h-4" />
          </a>
        </div>
      </div>
    )
  }

  // Grid & Masonry View
  return (
    <div
      className={`bg-white rounded-xl border overflow-hidden transition-all duration-200 flex flex-col group relative ${
        isSelected ? 'border-indigo-600 ring-2 ring-indigo-500/20 shadow-xs' : 'border-slate-200 hover:shadow-xs hover:border-slate-300'
      }`}
    >
      {/* Thumbnail */}
      <div
        onClick={onOpenPreview}
        className="relative aspect-4/3 w-full bg-slate-100 overflow-hidden cursor-pointer"
      >
        {item.thumbnail_url || item.drive_thumbnail_link ? (
          <img
            src={item.thumbnail_url || item.drive_thumbnail_link}
            alt={item.file_name}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
            loading="lazy"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-slate-400">
            <Image className="w-8 h-8" />
          </div>
        )}

        {/* Top Floating Controls */}
        <div className="absolute top-2 left-2 flex items-center gap-1.5 z-10">
          {/* Multi-select checkbox */}
          {onToggleSelect && (
            <div
              onClick={e => e.stopPropagation()}
              className="bg-white/90 backdrop-blur-xs rounded-md p-1 shadow-xs flex items-center justify-center"
            >
              <input
                type="checkbox"
                checked={isSelected}
                onChange={onToggleSelect}
                className="w-3.5 h-3.5 rounded text-indigo-600 border-slate-300 focus:ring-indigo-500 cursor-pointer"
              />
            </div>
          )}

          {/* Storage source badge */}
          <div className="bg-slate-900/80 backdrop-blur-xs text-white text-[10px] font-semibold px-2 py-0.5 rounded-md flex items-center gap-1">
            {item.storage_source === 'box' ? (
              <><Cloud className="w-3 h-3 text-sky-400" /> Box</>
            ) : (
              <><HardDrive className="w-3 h-3 text-blue-400" /> Drive</>
            )}
          </div>
        </div>

        {/* Top Right: Favourite Button */}
        {onToggleFavourite && (
          <div className="absolute top-2 right-2 z-10" onClick={e => e.stopPropagation()}>
            <button
              onClick={onToggleFavourite}
              className={`p-1.5 rounded-full backdrop-blur-xs transition-colors shadow-xs ${
                item.is_favourite
                  ? 'bg-rose-500 text-white'
                  : 'bg-white/80 text-slate-600 hover:text-rose-500 hover:bg-white'
              }`}
              title={item.is_favourite ? 'Remove favourite' : 'Save favourite'}
            >
              <Heart className={`w-3.5 h-3.5 ${item.is_favourite ? 'fill-current' : ''}`} />
            </button>
          </div>
        )}

        {/* Bottom Bar on Thumbnail: Primary Category Pill */}
        <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between pointer-events-none">
          <span className="bg-indigo-950/85 text-indigo-200 text-[10px] font-bold px-2 py-0.5 rounded-md backdrop-blur-xs truncate max-w-[80%] flex items-center gap-1">
            <Sparkles className="w-2.5 h-2.5 text-indigo-400 shrink-0" />
            <span className="truncate">{primaryCategory}</span>
          </span>
          <span className="bg-black/60 text-white text-[10px] font-medium px-1.5 py-0.5 rounded backdrop-blur-xs">
            {confidencePercent}%
          </span>
        </div>
      </div>

      {/* Card Content */}
      <div className="p-3.5 flex-1 flex flex-col justify-between space-y-2.5">
        <div>
          <h4
            onClick={onOpenPreview}
            className="font-bold text-slate-900 text-xs sm:text-sm line-clamp-1 group-hover:text-indigo-600 transition-colors cursor-pointer"
            title={item.file_name}
          >
            {item.file_name}
          </h4>

          <p className="text-[11px] text-slate-500 line-clamp-2 mt-1 leading-relaxed">
            {item.ai_description || item.description || 'AI classified visual asset.'}
          </p>
        </div>

        {/* Detected Objects Tags */}
        {item.detected_objects && item.detected_objects.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {item.detected_objects.slice(0, 2).map(obj => (
              <span
                key={obj}
                className="text-[9px] font-medium px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 truncate max-w-[120px]"
              >
                {obj}
              </span>
            ))}
            {item.detected_objects.length > 2 && (
              <span className="text-[9px] text-slate-400">
                +{item.detected_objects.length - 2} more
              </span>
            )}
          </div>
        )}

        {/* Card Footer */}
        <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-xs">
          <span className="text-[10px] text-slate-400">
            {item.capture_date?.substring(0, 10) || 'Archived'}
          </span>

          <div className="flex items-center gap-1">
            <button
              onClick={onOpenPreview}
              className="text-[11px] font-semibold text-indigo-600 hover:text-indigo-700 bg-indigo-50/80 hover:bg-indigo-100 px-2 py-1 rounded-md transition-colors flex items-center gap-1"
            >
              <Sliders className="w-3 h-3" />
              <span>Review</span>
            </button>
            <a
              href={item.drive_url}
              target="_blank"
              rel="noopener noreferrer"
              className="p-1 rounded text-slate-400 hover:text-slate-800 transition-colors"
              title="Open Original Cloud File"
            >
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>
      </div>
    </div>
  )
}
