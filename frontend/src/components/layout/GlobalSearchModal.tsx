import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, Image as ImageIcon, BookOpen, X, ArrowRight, AlertCircle, ExternalLink, Sparkles } from 'lucide-react'
import { searchService } from '../../services/search.service'
import { MediaItem } from '../../types/media'
import { FactItem } from '../../types/facts'
import { Badge } from '../ui/Badge'
import { getOriginalDriveSource } from '../../utils/driveSource'
import { formatDistinctDate, resolveFactSourceLink } from '../../utils/factualAnswer'
import { FactualAnswerPanel } from '../facts/FactualAnswerPanel'

interface GlobalSearchModalProps {
  isOpen: boolean
  onClose: () => void
}

export const GlobalSearchModal: React.FC<GlobalSearchModalProps> = ({ isOpen, onClose }) => {
  const [query, setQuery] = useState('')
  const [mediaResults, setMediaResults] = useState<MediaItem[]>([])
  const [factsResults, setFactsResults] = useState<FactItem[]>([])
  const [loading, setLoading] = useState(false)
  const [searchError, setSearchError] = useState<string | null>(null)
  const [retryTick, setRetryTick] = useState(0)
  const [showFactualQA, setShowFactualQA] = useState(false)
  const [askSignal, setAskSignal] = useState(0)
  const navigate = useNavigate()

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen, onClose])

  useEffect(() => {
    if (!query.trim()) {
      setMediaResults([])
      setFactsResults([])
      setSearchError(null)
      setLoading(false)
      return
    }

    setLoading(true)
    setSearchError(null)
    const timer = setTimeout(async () => {
      try {
        const res = await searchService.globalSearch(query, 6)
        setMediaResults(res.media || [])
        setFactsResults(res.facts || [])
      } catch (e: any) {
        setSearchError(e?.message || 'Unable to execute archive search.')
        setMediaResults([])
        setFactsResults([])
      } finally {
        setLoading(false)
      }
    }, 220)

    return () => clearTimeout(timer)
  }, [query, retryTick])

  if (!isOpen) return null

  const handleSelectMedia = (id: string) => {
    onClose()
    navigate(`/media/${id}`)
  }

  const handleBrowseAllMedia = () => {
    onClose()
    navigate(`/media?search=${encodeURIComponent(query)}`)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center p-4 sm:p-6 sm:pt-20 overflow-y-auto">
      <div
        className="fixed inset-0 bg-slate-950/50 backdrop-blur-xs transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      <div
        className="relative w-full max-w-2xl bg-white rounded-2xl shadow-elevated border border-slate-200 overflow-hidden z-10"
        role="dialog"
        aria-modal="true"
      >
        <div className="p-4 border-b border-slate-200 flex items-center gap-3 bg-slate-50/70">
          <Search className="w-5 h-5 text-slate-500 shrink-0" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search indexed media, species, habitats, categories, or keywords..."
            className="w-full bg-transparent text-sm sm:text-base text-slate-900 placeholder:text-slate-400 focus:outline-none"
          />
          {query && (
            <button
              type="button"
              onClick={() => {
                setShowFactualQA(true)
                setAskSignal(s => s + 1)
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-cws-navy text-white text-[11px] font-semibold hover:bg-slate-800 shrink-0"
            >
              <Sparkles className="w-3 h-3" />
              <span>Ask QA</span>
            </button>
          )}
          {query && (
            <button
              onClick={() => {
                setQuery('')
                setShowFactualQA(false)
              }}
              className="p-1 rounded text-slate-400 hover:text-slate-600"
              aria-label="Clear search"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        <div className="max-h-[60vh] overflow-y-auto p-4 space-y-5">
          {showFactualQA && (
            <div className="pb-4 border-b border-slate-200 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-cws-navy uppercase tracking-wider flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5" />
                  Evidence-Based Factual Answer
                </span>
                <button
                  type="button"
                  onClick={() => setShowFactualQA(false)}
                  className="text-[11px] text-slate-400 hover:text-slate-700"
                >
                  Hide Q&A
                </button>
              </div>
              <FactualAnswerPanel
                initialQuestion={query}
                autoAskSignal={askSignal}
                compact
                onNavigate={onClose}
              />
            </div>
          )}
          {loading ? (
            <div className="py-12 text-center text-sm text-slate-400">
              Searching CWS SMART ARCHIVE...
            </div>
          ) : searchError ? (
            <div className="py-8 text-center space-y-2">
              <div className="inline-flex items-center gap-1.5 text-sm font-medium text-rose-700">
                <AlertCircle className="w-4 h-4" />
                <span>{searchError}</span>
              </div>
              <div>
                <button
                  onClick={() => setRetryTick(t => t + 1)}
                  className="text-xs font-semibold text-cws-navy underline hover:text-cws-green"
                >
                  Retry Search
                </button>
              </div>
            </div>
          ) : query.trim() === '' ? (
            <div className="py-8 text-center text-xs text-slate-500">
              Enter keywords, species names, habitats, or natural-language queries to search the archive.
            </div>
          ) : mediaResults.length === 0 && factsResults.length === 0 ? (
            <div className="py-10 text-center space-y-1">
              <p className="text-sm font-semibold text-slate-800">No results found for "{query}"</p>
              <p className="text-xs text-slate-500">
                Try broader terms or clear filters in the Media Library.
              </p>
            </div>
          ) : (
            <>
              {mediaResults.length > 0 && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider px-1">
                    <span className="flex items-center gap-1.5">
                      <ImageIcon className="w-3.5 h-3.5 text-cws-green" />
                      Media Records ({mediaResults.length})
                    </span>
                    <button
                      onClick={handleBrowseAllMedia}
                      className="text-cws-navy hover:underline flex items-center gap-1 capitalize font-medium"
                    >
                      View in Media Library <ArrowRight className="w-3 h-3" />
                    </button>
                  </div>
                  <div className="space-y-1">
                    {mediaResults.map(item => {
                      const originalSource = getOriginalDriveSource(item)
                      return (
                        <div
                          key={item.id}
                          onClick={() => handleSelectMedia(item.id)}
                          className="p-2.5 rounded-xl hover:bg-slate-50 border border-transparent hover:border-slate-200 cursor-pointer transition-all flex items-center justify-between gap-3 group"
                        >
                          <div className="flex items-center gap-3 overflow-hidden">
                            <img
                              src={item.thumbnail_url}
                              alt={item.file_name}
                              className="w-12 h-12 rounded-lg object-cover bg-slate-100 shrink-0"
                            />
                            <div className="truncate">
                              <div className="text-sm font-semibold text-slate-900 group-hover:text-cws-navy truncate">
                                {item.species_common || item.file_name}
                              </div>
                              <div className="text-xs text-slate-500 truncate">
                                {item.location || 'Location not specified'} • {item.media_type}
                              </div>
                            </div>
                          </div>
                          <div className="flex items-center gap-2 shrink-0">
                            {originalSource.available && originalSource.url ? (
                              <a
                                href={originalSource.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                onClick={e => e.stopPropagation()}
                                title="Open Original in Google Drive"
                                className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-600 hover:text-cws-navy px-2 py-1 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 transition-colors"
                              >
                                <span>Open Original</span>
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            ) : (
                              <span
                                title={originalSource.reason || 'Original Drive file unavailable'}
                                onClick={e => e.stopPropagation()}
                                className="inline-flex items-center text-[11px] text-slate-400 px-2 py-1 rounded-lg bg-slate-50 border border-slate-200"
                              >
                                Unavailable
                              </span>
                            )}
                            <Badge
                              variant={item.review_status === 'verified' ? 'success' : 'warning'}
                              size="sm"
                            >
                              {item.review_status === 'verified' ? 'Verified' : 'Pending Review'}
                            </Badge>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}

              {factsResults.length > 0 && (
                <div className="space-y-2 pt-3 border-t border-slate-100">
                  <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider px-1 flex items-center gap-1.5">
                    <BookOpen className="w-3.5 h-3.5 text-cws-navy" />
                    Related Institutional Facts ({factsResults.length})
                  </div>
                  <div className="space-y-1.5">
                    {factsResults.map(fact => {
                      const srcLink = resolveFactSourceLink(fact)
                      return (
                        <div
                          key={fact.id}
                          className="p-3 rounded-xl bg-slate-50/70 border border-slate-100 space-y-1.5"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <h4 className="text-sm font-semibold text-slate-900">{fact.title}</h4>
                            <Badge
                              variant={fact.approval_status === 'approved' ? 'success' : 'neutral'}
                              size="sm"
                            >
                              {fact.approval_status}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-600 line-clamp-2">{fact.fact_value}</p>
                          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
                            <span>
                              {fact.reporting_period} • Source: {fact.source_document_name} • Source Date:{' '}
                              {fact.display_publication_date || formatDistinctDate(fact.source_published_at)} • Ingested:{' '}
                              {formatDistinctDate(fact.archive_ingested_at || fact.created_at)}
                            </span>
                            {srcLink.available && srcLink.url ? (
                              <a
                                href={srcLink.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1 text-cws-navy font-semibold hover:underline"
                              >
                                <span>Open Source</span>
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            ) : (
                              <span className="text-amber-700 font-medium">Original source unavailable</span>
                            )}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        <div className="p-3 bg-slate-50 border-t border-slate-100 text-xs text-slate-500 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span>Press</span>
            <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded text-[10px]">Esc</kbd>
            <span>to close</span>
          </div>
          <span className="text-[11px] text-slate-400">Centre for Wildlife Studies</span>
        </div>
      </div>
    </div>
  )
}
