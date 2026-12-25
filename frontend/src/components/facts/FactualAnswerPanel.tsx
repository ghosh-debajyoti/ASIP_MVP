import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  BookOpen,
  ExternalLink,
  AlertTriangle,
  CheckCircle2,
  Calendar,
  Clock,
  FileText,
  Sparkles,
} from 'lucide-react'
import { searchService } from '../../services/search.service'
import { FactualAnswerResponse } from '../../types/facts'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Alert } from '../ui/Alert'
import { MediaRightsBadges } from '../media/MediaRightsAndSource'
import {
  formatDistinctDate,
  getEvidenceStatusMeta,
  resolveFactSourceLink,
} from '../../utils/factualAnswer'

interface FactualAnswerPanelProps {
  initialQuestion?: string
  initialResult?: FactualAnswerResponse | null
  autoAskSignal?: number
  compact?: boolean
  selectedDocumentNames?: string[]
  selectedFactIds?: string[]
  includeVerifiedMedia?: boolean
  quickQueries?: string[]
  placeholder?: string
  onNavigate?: () => void
}

export const FactualAnswerPanel: React.FC<FactualAnswerPanelProps> = ({
  initialQuestion = '',
  initialResult = null,
  autoAskSignal = 0,
  compact = false,
  selectedDocumentNames,
  selectedFactIds,
  includeVerifiedMedia,
  quickQueries,
  placeholder = "Ask a factual question or enter keywords (e.g. 'What does the approved document say about camera trap effort?')",
  onNavigate,
}) => {
  const [question, setQuestion] = useState(initialQuestion)
  const [loading, setLoading] = useState(false)
  const [verifySources, setVerifySources] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<FactualAnswerResponse | null>(initialResult)

  const hasSelection = Boolean(
    (selectedDocumentNames && selectedDocumentNames.length > 0) ||
      (selectedFactIds && selectedFactIds.length > 0)
  )
  const effectiveIncludeMedia = includeVerifiedMedia ?? !hasSelection

  useEffect(() => {
    setQuestion(initialQuestion)
  }, [initialQuestion])

  const executeQuery = async (targetQuestion: string) => {
    const clean = targetQuestion.trim()
    if (clean.length < 2) {
      setError('Please enter at least 2 characters for an archive question.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      const res = await searchService.askQuestion(clean, {
        includeVerifiedMedia: effectiveIncludeMedia,
        verifySources,
        selectedDocumentNames,
        selectedFactIds,
      })
      setResult(res)
    } catch (err: any) {
      setError(err?.message || 'Unable to query approved archive evidence.')
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (autoAskSignal > 0 && initialQuestion.trim().length >= 2) {
      executeQuery(initialQuestion)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoAskSignal])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    executeQuery(question)
  }

  const statusMeta = result ? getEvidenceStatusMeta(result.evidence_status) : null

  return (
    <div className="space-y-4">
      <form onSubmit={handleSubmit} className="space-y-2.5">
        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            aria-label="Fact lookup query"
            value={question}
            onChange={e => setQuestion(e.target.value)}
            placeholder={placeholder}
            className="flex-1 text-xs sm:text-sm px-3.5 py-2.5 rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
          />
          <Button
            type="submit"
            variant="primary"
            size={compact ? 'sm' : 'md'}
            isLoading={loading}
            leftIcon={<Sparkles className="w-3.5 h-3.5" />}
          >
            Search Facts
          </Button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <label className="inline-flex items-center gap-2 text-[11px] text-slate-500 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={verifySources}
              onChange={e => setVerifySources(e.target.checked)}
              className="rounded border-slate-300 text-cws-navy focus:ring-cws-navy/20"
            />
            <span>Verify live Google Drive source accessibility (read-only)</span>
          </label>
          <span className="text-[11px] text-slate-500">
            {hasSelection
              ? `Scope: ${selectedDocumentNames?.length || selectedFactIds?.length} selected approved source(s)${
                  selectedDocumentNames && selectedDocumentNames.length > 0
                    ? ` (${selectedDocumentNames.join(', ')})`
                    : ''
                }`
              : 'Scope: All approved sources only (pending, outdated & unknown excluded)'}
          </span>
        </div>

        {quickQueries && quickQueries.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            <span className="text-[11px] text-slate-400">Try approved topics:</span>
            {quickQueries.map(q => (
              <button
                key={q}
                type="button"
                onClick={() => {
                  setQuestion(q)
                  executeQuery(q)
                }}
                className="text-[11px] px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 transition-colors text-left"
              >
                {q}
              </button>
            ))}
          </div>
        )}
      </form>

      {error && (
        <Alert variant="error" title="Archive Q&A Failed">
          {error}
        </Alert>
      )}

      {result && statusMeta && (
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Badge variant={statusMeta.badgeVariant} size="sm">
                {statusMeta.label}
              </Badge>
              <span className="text-[11px] text-slate-500">
                Grounded Retrieval Only • {result.sources.length} source{result.sources.length === 1 ? '' : 's'}
              </span>
            </div>
          </div>

          <div className="text-xs text-slate-700 bg-white px-3 py-2 rounded-lg border border-slate-200/80">
            <span className="font-semibold text-slate-500 mr-1.5">Search Query:</span>
            <span className="font-medium text-slate-900">"{result.question}"</span>
          </div>

          {!result.sufficient_evidence && (
            <Alert variant={statusMeta.alertVariant} title={statusMeta.label}>
              <div className="space-y-1.5">
                <p>{result.fallback_message || result.answer_summary}</p>
                {result.missing_details.length > 0 && (
                  <ul className="list-disc pl-4 text-xs space-y-0.5">
                    {result.missing_details.map((detail, i) => (
                      <li key={i}>{detail}</li>
                    ))}
                  </ul>
                )}
                {result.recommended_evidence && (
                  <p className="text-xs font-medium pt-0.5">
                    Needed evidence: {result.recommended_evidence}
                  </p>
                )}
              </div>
            </Alert>
          )}

          {result.sufficient_evidence && (
            <div className="space-y-1">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Verified Answer (Approved Sources Only)
              </div>
              <p className="text-xs sm:text-sm text-slate-900 font-medium leading-relaxed">
                {result.answer_summary}
              </p>
            </div>
          )}

          {/* Conflicting Evidence Warning Details */}
          {result.conflicts.length > 0 && (
            <div className="space-y-2 pt-2 border-t border-slate-200">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-rose-700 flex items-center gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>Conflicting Approved Evidence</span>
              </div>
              <div className="space-y-1.5">
                {result.conflicts.map((conflict, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-900"
                  >
                    {conflict.summary}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Documented Facts (separated strictly from synthesis) */}
          {result.documented_facts.length > 0 && (
            <div className="space-y-2 pt-2 border-t border-slate-200">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                <span>Documented Facts ({result.documented_facts.length})</span>
              </div>
              <div className="space-y-1.5">
                {result.documented_facts.map(claim => (
                  <div
                    key={claim.claim_id}
                    className="p-2.5 rounded-lg bg-white border border-slate-200 space-y-1 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-slate-900">{claim.statement}</span>
                      <Badge variant="neutral" size="sm">
                        {claim.category}
                      </Badge>
                    </div>
                    {claim.supporting_excerpt && claim.supporting_excerpt !== claim.statement && (
                      <p className="text-[11px] text-slate-600 italic">
                        Excerpt: "{claim.supporting_excerpt}"
                      </p>
                    )}
                    {claim.reporting_period && (
                      <div className="text-[11px] text-slate-400">
                        Reporting Period: {claim.reporting_period}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Missing detail warnings on supported answers (e.g. unavailable publication date) */}
          {result.sufficient_evidence && result.missing_details.length > 0 && (
            <Alert variant="warning" title="Partial Source Metadata Notice">
              <ul className="list-disc pl-4 text-xs space-y-0.5">
                {result.missing_details.map((note, idx) => (
                  <li key={idx}>{note}</li>
                ))}
              </ul>
            </Alert>
          )}

          {/* Phase 4 Source Attribution & Date Verification */}
          {result.sources.length > 0 && (
            <div className="space-y-2 pt-2 border-t border-slate-200">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                <BookOpen className="w-3.5 h-3.5 text-cws-navy" />
                <span>Source Attribution & Dates ({result.sources.length})</span>
              </div>
              <div className="space-y-2">
                {result.sources.map(src => {
                  const link = resolveFactSourceLink(src)
                  return (
                    <div
                      key={src.source_id}
                      className="p-3 rounded-lg bg-white border border-slate-200 space-y-2 text-xs"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="font-semibold text-slate-900 flex items-center gap-1.5">
                            <FileText className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                            <span className="truncate">{src.title}</span>
                          </div>
                          <div className="text-[11px] text-slate-500 truncate">
                            Record: {src.record_title}
                            {src.reporting_period ? ` • Period: ${src.reporting_period}` : ''}
                          </div>
                        </div>

                        <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                          <Badge
                            variant={src.source_type === 'approved_fact' ? 'success' : 'info'}
                            size="sm"
                          >
                            {src.source_type === 'approved_fact'
                              ? `Approval: ${
                                  (src.approval_status || 'approved').toLowerCase() === 'approved'
                                    ? 'Approved'
                                    : src.approval_status
                                }`
                              : 'Verified Media'}
                          </Badge>
                          {src.source_type === 'approved_fact' && src.approved_by && (
                            <span className="text-[10px] text-slate-500">
                              by {src.approved_by}
                            </span>
                          )}
                          {src.source_type === 'verified_media' && (
                            <MediaRightsBadges
                              usageRightsStatus={src.usage_rights_status}
                              externalUseStatus={src.external_use_status}
                            />
                          )}
                          {src.source_type === 'verified_media' && (
                            <Link
                              to={`/media/${src.source_id}`}
                              onClick={() => onNavigate?.()}
                              className="text-[11px] font-semibold text-cws-navy hover:underline px-1.5"
                            >
                              View Asset
                            </Link>
                          )}
                        </div>
                      </div>

                      {src.supporting_excerpt && (
                        <p className="text-[11px] text-slate-600 bg-slate-50 p-2 rounded border border-slate-100">
                          Supporting Excerpt: "{src.supporting_excerpt}"
                        </p>
                      )}

                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-[11px] text-slate-600">
                        <div className="flex items-center gap-1">
                          <Calendar className="w-3 h-3 text-slate-400 shrink-0" />
                          <span>
                            Source Date:{' '}
                            <strong className={src.publication_date ? 'text-slate-800' : 'text-amber-700'}>
                              {src.display_publication_date || formatDistinctDate(src.publication_date)}
                            </strong>
                          </span>
                        </div>
                        <div className="flex items-center gap-1">
                          <Clock className="w-3 h-3 text-slate-400 shrink-0" />
                          <span>
                            Modified:{' '}
                            <strong className="text-slate-800">
                              {src.display_modified_date || formatDistinctDate(src.source_modified_at)}
                            </strong>
                          </span>
                        </div>
                        <div className="flex items-center gap-1">
                          <Clock className="w-3 h-3 text-slate-400 shrink-0" />
                          <span>
                            Archive Ingested:{' '}
                            <strong className="text-slate-800">
                              {formatDistinctDate(src.source_indexed_at || src.archive_ingested_at)}
                            </strong>
                          </span>
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-slate-100">
                        {link.available && link.url ? (
                          <a
                            href={link.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-[11px] font-semibold text-cws-navy hover:underline"
                          >
                            <span>
                              {src.source_type === 'verified_media'
                                ? 'Open Original in Google Drive'
                                : 'Open Original Source'}
                            </span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        ) : (
                          <span className="text-[11px] text-amber-700 font-medium">
                            Original source unavailable
                          </span>
                        )}
                        {src.accessibility_message && (
                          <span className="text-[10px] text-slate-400">
                            {src.accessibility_message}
                          </span>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
