import React from 'react'
import { Link } from 'react-router-dom'
import { MediaItem } from '../../types/media'
import { Badge } from '../ui/Badge'
import { ExternalLink, Video, Image, MapPin, Eye, CheckCircle2, Clock } from 'lucide-react'

interface MediaCardProps {
  item: MediaItem
  viewMode?: 'grid' | 'list'
}

export const MediaCard: React.FC<MediaCardProps> = ({ item, viewMode = 'grid' }) => {
  const isVideo = item.media_type === 'video'

  const usageRightsBadge = {
    known: <Badge variant="neutral" size="sm">Rights: Known</Badge>,
    unknown: <Badge variant="warning" size="sm">Rights: Unknown</Badge>,
    restricted: <Badge variant="danger" size="sm">Rights: Restricted</Badge>,
  }[item.usage_rights_status]

  if (viewMode === 'list') {
    return (
      <div className="bg-white rounded-xl border border-cws-border p-4 hover:shadow-card hover:border-cws-navy-300 transition-all flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 group">
        <div className="flex items-center gap-4 flex-1 min-w-0">
          <div className="relative w-20 h-20 rounded-lg overflow-hidden bg-slate-100 shrink-0">
            <img
              src={item.thumbnail_url}
              alt={item.file_name}
              className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
              loading="lazy"
            />
            {isVideo && (
              <span className="absolute bottom-1 right-1 bg-cws-navy-950/80 text-white p-1 rounded">
                <Video className="w-3 h-3" />
              </span>
            )}
          </div>
          <div className="space-y-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h4 className="font-semibold text-cws-navy text-sm hover:underline truncate">
                <Link to={`/media/${item.id}`}>{item.species_common || item.file_name}</Link>
              </h4>
              {item.species_scientific && (
                <span className="text-xs italic text-cws-text-muted">
                  ({item.species_scientific})
                </span>
              )}
            </div>
            <p className="text-xs text-cws-text-secondary truncate max-w-lg">
              {item.description}
            </p>
            <div className="flex items-center gap-3 text-xs text-cws-text-muted flex-wrap">
              <span className="flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-slate-400" />
                {item.location || 'Location not specified'}
              </span>
              <span>•</span>
              <span>{item.capture_date || 'Date not recorded'}</span>
            </div>
          </div>
        </div>

        <div className="flex sm:flex-col items-center sm:items-end justify-between sm:justify-center gap-2 w-full sm:w-auto shrink-0 border-t sm:border-t-0 pt-3 sm:pt-0 border-cws-borderSubtle">
          <div className="flex items-center gap-1.5">
            {item.review_status === 'verified' ? (
              <Badge variant="success" size="sm" icon={<CheckCircle2 className="w-3 h-3" />}>
                Verified
              </Badge>
            ) : (
              <Badge variant="warning" size="sm" icon={<Clock className="w-3 h-3" />}>
                Review Pending
              </Badge>
            )}
            {usageRightsBadge}
          </div>
          <div className="flex items-center gap-2 mt-1">
            <Link
              to={`/media/${item.id}`}
              className="text-xs font-semibold text-cws-navy hover:text-cws-green px-2.5 py-1 rounded bg-slate-50 border border-slate-200"
            >
              Details
            </Link>
            <a
              href={item.drive_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs font-medium text-slate-500 hover:text-cws-navy p-1"
              title="Open Original in Google Drive"
            >
              <ExternalLink className="w-4 h-4" />
            </a>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-xl border border-cws-border overflow-hidden hover:shadow-card hover:border-cws-navy-300 transition-all duration-200 flex flex-col group">
      {/* Thumbnail */}
      <div className="relative aspect-4/3 w-full bg-slate-100 overflow-hidden">
        <img
          src={item.thumbnail_url}
          alt={item.file_name}
          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
          loading="lazy"
        />
        {/* Media Type pill */}
        <div className="absolute top-2.5 left-2.5 flex items-center gap-1 bg-cws-navy-950/75 backdrop-blur-xs text-white text-[11px] font-medium px-2 py-0.5 rounded-md">
          {isVideo ? (
            <>
              <Video className="w-3 h-3 text-cws-yellow" />
              <span>Video</span>
            </>
          ) : (
            <>
              <Image className="w-3 h-3 text-emerald-300" />
              <span>Photo</span>
            </>
          )}
        </div>

        {/* Verification badge on image */}
        <div className="absolute top-2.5 right-2.5">
          {item.review_status === 'verified' ? (
            <span className="bg-emerald-600/90 text-white text-[10px] font-semibold px-2 py-0.5 rounded-full backdrop-blur-xs flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" /> Verified
            </span>
          ) : (
            <span className="bg-amber-600/90 text-white text-[10px] font-semibold px-2 py-0.5 rounded-full backdrop-blur-xs flex items-center gap-1">
              <Clock className="w-3 h-3" /> Pending Review
            </span>
          )}
        </div>
      </div>

      {/* Metadata Body */}
      <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
        <div className="space-y-1.5">
          <h4 className="font-semibold text-cws-navy text-sm line-clamp-1 group-hover:text-cws-green transition-colors">
            {item.species_common || item.file_name}
          </h4>

          {item.species_scientific ? (
            <p className="text-xs italic text-cws-text-muted truncate">
              {item.species_scientific}
            </p>
          ) : (
            <p className="text-xs text-slate-400">Species: Not specified</p>
          )}

          <p className="text-xs text-cws-text-secondary line-clamp-2 leading-relaxed">
            {item.description}
          </p>
        </div>

        <div className="space-y-2 pt-2 border-t border-cws-borderSubtle">
          <div className="flex items-center justify-between text-xs text-cws-text-muted">
            <span className="flex items-center gap-1 truncate max-w-[170px]" title={item.location}>
              <MapPin className="w-3.5 h-3.5 shrink-0 text-slate-400" />
              <span className="truncate">{item.location || 'Location not specified'}</span>
            </span>
            <span className="shrink-0">{item.capture_date?.substring(0, 7) || 'Unrecorded'}</span>
          </div>

          <div className="flex items-center justify-between gap-1 pt-1">
            {usageRightsBadge}

            <div className="flex items-center gap-1.5">
              <Link
                to={`/media/${item.id}`}
                className="inline-flex items-center gap-1 text-xs font-semibold text-cws-navy hover:text-cws-green bg-slate-50 hover:bg-slate-100 px-2 py-1 rounded border border-slate-200 transition-colors"
              >
                <Eye className="w-3.5 h-3.5" />
                <span>Details</span>
              </Link>
              <a
                href={item.drive_url}
                target="_blank"
                rel="noopener noreferrer"
                className="p-1 rounded text-slate-400 hover:text-cws-navy hover:bg-slate-100 transition-colors"
                title="Open Original in Google Drive"
              >
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
