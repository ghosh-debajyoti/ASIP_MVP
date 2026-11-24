import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, Image, BookOpen, ExternalLink, X, ArrowRight } from 'lucide-react'
import { mediaService } from '../../services/media.service'
import { factsService } from '../../services/facts.service'
import { MediaItem } from '../../types/media'
import { FactItem } from '../../types/facts'
import { Badge } from '../ui/Badge'

interface GlobalSearchModalProps {
  isOpen: boolean
  onClose: () => void
}

export const GlobalSearchModal: React.FC<GlobalSearchModalProps> = ({ isOpen, onClose }) => {
  const [query, setQuery] = useState('')
  const [mediaResults, setMediaResults] = useState<MediaItem[]>([])
  const [factsResults, setFactsResults] = useState<FactItem[]>([])
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        if (isOpen) onClose()
        else {
          // Open handled by parent or shortcut
        }
      }
      if (e.key === 'Escape' && isOpen) {
        onClose()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isOpen, onClose])

  // Debounced search across Media and Facts
  useEffect(() => {
    if (!query.trim()) {
      setMediaResults([])
      setFactsResults([])
      setLoading(false)
      return
    }

    setLoading(true)
    const timer = setTimeout(async () => {
      try {
        const [mRes, fRes] = await Promise.all([
          mediaService.getMedia({ search: query, pageSize: 4 }),
          factsService.getFacts({ search: query, pageSize: 4 }),
        ])
        setMediaResults(mRes.items)
        setFactsResults(fRes.items)
      } catch (e) {
        console.error('Global search error', e)
      } finally {
        setLoading(false)
      }
    }, 200)

    return () => clearTimeout(timer)
  }, [query])

  if (!isOpen) return null

  const handleSelectMedia = (id: string) => {
    onClose()
    navigate(`/media/${id}`)
  }

  const handleSelectFact = (id: string) => {
    onClose()
    navigate(`/facts/${id}`)
  }

  const handleBrowseAllMedia = () => {
    onClose()
    navigate(`/media?search=${encodeURIComponent(query)}`)
  }

  const handleBrowseAllFacts = () => {
    onClose()
    navigate(`/facts?search=${encodeURIComponent(query)}`)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center p-4 sm:p-6 sm:pt-20 overflow-y-auto">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-cws-navy-950/60 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Search Container */}
      <div
        className="relative w-full max-w-2xl bg-white rounded-2xl shadow-elevated border border-cws-border overflow-hidden z-10"
        role="dialog"
        aria-modal="true"
      >
        {/* Search Input Bar */}
        <div className="p-4 border-b border-cws-border flex items-center gap-3 bg-slate-50/50">
          <Search className="w-5 h-5 text-cws-navy shrink-0" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search wildlife photos, videos, species, locations or institutional facts..."
            className="w-full bg-transparent text-sm sm:text-base text-cws-text-primary placeholder:text-slate-400 focus:outline-none"
          />
          {query && (
            <button
              onClick={() => setQuery('')}
              className="p-1 rounded text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Results Area */}
        <div className="max-h-[60vh] overflow-y-auto p-4 space-y-5">
          {loading ? (
            <div className="py-12 text-center text-sm text-slate-400">
              Searching CWS archive and institutional records...
            </div>
          ) : query.trim() === '' ? (
            <div className="py-8 text-center">
              <p className="text-sm text-cws-text-secondary">
                Type keywords like <span className="font-semibold text-cws-navy">"Elephant"</span>,{' '}
                <span className="font-semibold text-cws-navy">"Tiger"</span>,{' '}
                <span className="font-semibold text-cws-navy">"Wild Seve"</span>, or{' '}
                <span className="font-semibold text-cws-navy">"Bandipur"</span>
              </p>
            </div>
          ) : mediaResults.length === 0 && factsResults.length === 0 ? (
            <div className="py-10 text-center space-y-1">
              <p className="text-sm font-semibold text-cws-text-primary">No results found for "{query}"</p>
              <p className="text-xs text-cws-text-secondary">
                Try searching by common species name, reserve location, or CWS programme title.
              </p>
            </div>
          ) : (
            <>
              {/* Media Results Section */}
              {mediaResults.length > 0 && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs font-bold text-cws-text-muted uppercase tracking-wider px-1">
                    <span className="flex items-center gap-1.5">
                      <Image className="w-3.5 h-3.5 text-cws-green" />
                      Wildlife Media Records ({mediaResults.length})
                    </span>
                    <button
                      onClick={handleBrowseAllMedia}
                      className="text-cws-green hover:underline flex items-center gap-1 capitalize font-medium"
                    >
                      View all media <ArrowRight className="w-3 h-3" />
                    </button>
                  </div>
                  <div className="space-y-1">
                    {mediaResults.map(item => (
                      <div
                        key={item.id}
                        onClick={() => handleSelectMedia(item.id)}
                        className="p-2.5 rounded-xl hover:bg-slate-50 border border-transparent hover:border-cws-border cursor-pointer transition-all flex items-center justify-between gap-3 group"
                      >
                        <div className="flex items-center gap-3 overflow-hidden">
                          <img
                            src={item.thumbnail_url}
                            alt={item.file_name}
                            className="w-12 h-12 rounded-lg object-cover bg-slate-100 shrink-0"
                          />
                          <div className="truncate">
                            <div className="text-sm font-semibold text-cws-text-primary group-hover:text-cws-navy truncate">
                              {item.species_common || item.file_name}
                            </div>
                            <div className="text-xs text-cws-text-secondary truncate">
                              {item.location || 'Location not specified'} • {item.media_type}
                            </div>
                          </div>
                        </div>
                        <Badge
                          variant={item.review_status === 'verified' ? 'success' : 'warning'}
                          size="sm"
                        >
                          {item.review_status === 'verified' ? 'Verified' : 'Pending Review'}
                        </Badge>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Facts Results Section */}
              {factsResults.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-cws-borderSubtle">
                  <div className="flex items-center justify-between text-xs font-bold text-cws-text-muted uppercase tracking-wider px-1">
                    <span className="flex items-center gap-1.5">
                      <BookOpen className="w-3.5 h-3.5 text-cws-navy" />
                      Approved Facts & Statistics ({factsResults.length})
                    </span>
                    <button
                      onClick={handleBrowseAllFacts}
                      className="text-cws-navy hover:underline flex items-center gap-1 capitalize font-medium"
                    >
                      View all facts <ArrowRight className="w-3 h-3" />
                    </button>
                  </div>
                  <div className="space-y-1">
                    {factsResults.map(fact => (
                      <div
                        key={fact.id}
                        onClick={() => handleSelectFact(fact.id)}
                        className="p-3 rounded-xl hover:bg-slate-50 border border-transparent hover:border-cws-border cursor-pointer transition-all space-y-1 group"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <h4 className="text-sm font-semibold text-cws-text-primary group-hover:text-cws-navy">
                            {fact.title}
                          </h4>
                          <Badge
                            variant={
                              fact.approval_status === 'approved'
                                ? 'success'
                                : fact.approval_status === 'pending'
                                ? 'warning'
                                : 'neutral'
                            }
                            size="sm"
                          >
                            {fact.approval_status}
                          </Badge>
                        </div>
                        <p className="text-xs text-cws-text-secondary line-clamp-2">
                          {fact.fact_value}
                        </p>
                        <div className="text-[11px] text-cws-text-muted">
                          Period: {fact.reporting_period} • Source: {fact.source_document_name}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="p-3 bg-slate-50 border-t border-cws-border text-xs text-cws-text-secondary flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span>Press</span>
            <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded text-[10px]">Esc</kbd>
            <span>to close</span>
          </div>
          <span className="text-[11px] text-slate-400">
            Centre for Wildlife Studies Media Layer
          </span>
        </div>
      </div>
    </div>
  )
}
