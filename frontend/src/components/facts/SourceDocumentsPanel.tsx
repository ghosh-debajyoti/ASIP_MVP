import React from 'react'
import { ExternalLink, RefreshCw, ShieldAlert } from 'lucide-react'
import { FactSourceDocumentSummary, FactStatus } from '../../types/facts'
import { resolveFactSourceLink } from '../../utils/factualAnswer'
import { Alert } from '../ui/Alert'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Skeleton } from '../ui/Skeleton'

export const APPROVAL_BADGE_MAP: Record<
  FactStatus,
  { label: string; variant: 'success' | 'warning' | 'danger' | 'neutral' }
> = {
  approved: { label: 'Approved Source', variant: 'success' },
  pending: { label: 'Pending Review (Excluded)', variant: 'warning' },
  outdated: { label: 'Outdated (Excluded)', variant: 'neutral' },
  unapproved: { label: 'Unapproved (Excluded)', variant: 'danger' },
  unknown: { label: 'Approval Unknown (Excluded)', variant: 'warning' },
}

interface SourceDocumentsPanelProps {
  approvedDocs: FactSourceDocumentSummary[]
  excludedDocs: FactSourceDocumentSummary[]
  selectedDocs: string[]
  isLoading: boolean
  isError: boolean
  errorMessage?: string | null
  isViewer: boolean
  onToggleDoc: (docName: string) => void
  onRetry: () => void
}

export const SourceDocumentsPanel: React.FC<SourceDocumentsPanelProps> = ({
  approvedDocs,
  excludedDocs,
  selectedDocs,
  isLoading,
  isError,
  errorMessage,
  isViewer,
  onToggleDoc,
  onRetry,
}) => {
  if (isLoading) {
    return (
      <div className="space-y-2.5" role="status" aria-live="polite">
        <p className="text-xs font-medium text-slate-500">
          Loading indexed source documents...
        </p>
        {[1, 2, 3].map(i => (
          <Skeleton key={i} className="h-20 rounded-xl" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <Alert variant="error" title="Unable to load source documents">
        <div className="space-y-2.5">
          <p className="text-xs">
            {errorMessage || 'Failed to retrieve indexed source documents from backend API.'}
          </p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onRetry}
            leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            Retry Loading Sources
          </Button>
        </div>
      </Alert>
    )
  }

  return (
    <>
      {approvedDocs.length === 0 ? (
        <Alert variant="warning" title="No Approved Source Documents">
          No approved source documents are currently available. Approve an eligible document before
          searching its facts.
        </Alert>
      ) : (
        <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
          {approvedDocs.map(doc => {
            const checked = selectedDocs.includes(doc.source_document_name)
            const srcLink = resolveFactSourceLink(doc)
            return (
              <label
                key={doc.document_key}
                className={`block p-3 rounded-xl border cursor-pointer transition-colors space-y-1.5 ${
                  checked
                    ? 'bg-cws-navy-50/50 border-cws-navy'
                    : 'bg-white border-slate-200 hover:border-slate-300'
                }`}
              >
                <div className="flex items-start gap-2.5">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => onToggleDoc(doc.source_document_name)}
                    className="mt-0.5 rounded border-slate-300 text-cws-navy focus:ring-cws-navy/20"
                  />
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="text-xs font-semibold text-slate-900 leading-snug">
                      {doc.source_document_name}
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant="success" size="sm">
                        Approved
                      </Badge>
                      <Badge variant="neutral" size="sm">
                        {doc.indexing_status === 'indexed' ? 'Indexed' : doc.indexing_status || 'Indexed'}
                      </Badge>
                      <span className="text-[11px] text-slate-500">
                        {doc.fact_count} fact{doc.fact_count === 1 ? '' : 's'}
                      </span>
                      {doc.restricted_access && (
                        <Badge variant="danger" size="sm">
                          Restricted Source
                        </Badge>
                      )}
                    </div>
                    {doc.source_attribution && (
                      <div className="text-[11px] text-slate-500 truncate">
                        {doc.source_attribution}
                      </div>
                    )}
                    <div className="text-[11px] text-slate-500 flex flex-wrap items-center gap-2">
                      <span>Source Date: {doc.display_publication_date}</span>
                      {srcLink.available && srcLink.url ? (
                        <a
                          href={srcLink.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          onClick={e => e.stopPropagation()}
                          className="inline-flex items-center gap-1 text-cws-navy font-medium hover:underline"
                        >
                          <span>Original</span>
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      ) : (
                        <span className="text-amber-700">Original source unavailable</span>
                      )}
                    </div>
                  </div>
                </div>
              </label>
            )
          })}
        </div>
      )}

      {!isViewer && excludedDocs.length > 0 && (
        <div className="pt-3 border-t border-slate-200 space-y-2">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-amber-800">
            <ShieldAlert className="w-3.5 h-3.5 text-amber-600" />
            <span>Excluded from Answers ({excludedDocs.length})</span>
          </div>
          <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
            {excludedDocs.map(doc => {
              const statusMeta = APPROVAL_BADGE_MAP[doc.approval_status] || APPROVAL_BADGE_MAP.unknown
              return (
                <div
                  key={doc.document_key}
                  className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 space-y-1 text-xs opacity-85"
                >
                  <div className="font-medium text-slate-700 truncate">
                    {doc.source_document_name}
                  </div>
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <Badge variant={statusMeta.variant} size="sm">
                      {statusMeta.label}
                    </Badge>
                    <span className="text-[10px] text-slate-400">
                      {doc.fact_count} fact{doc.fact_count === 1 ? '' : 's'}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </>
  )
}
