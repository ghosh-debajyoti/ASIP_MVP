import React, { useState, useMemo } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  BookOpen,
  CheckCircle2,
  ExternalLink,
  FileText,
  Lock,
  Plus,
  Search,
  ShieldAlert,
  Calendar,
} from 'lucide-react'
import { factsService } from '../services/facts.service'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import {
  FactCategory,
  FactItem,
  FactSourceDocumentSummary,
  FactStatus,
} from '../types/facts'
import { FactualAnswerPanel } from '../components/facts/FactualAnswerPanel'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Alert } from '../components/ui/Alert'
import { Modal } from '../components/ui/Modal'
import { Input } from '../components/ui/Input'
import { Select } from '../components/ui/Select'
import { Skeleton } from '../components/ui/Skeleton'
import { formatDistinctDate, resolveFactSourceLink } from '../utils/factualAnswer'

const APPROVAL_BADGE_MAP: Record<
  FactStatus,
  { label: string; variant: 'success' | 'warning' | 'danger' | 'neutral' }
> = {
  approved: { label: 'Approved Source', variant: 'success' },
  pending: { label: 'Pending Review (Excluded)', variant: 'warning' },
  outdated: { label: 'Outdated (Excluded)', variant: 'neutral' },
  unapproved: { label: 'Unapproved (Excluded)', variant: 'danger' },
  unknown: { label: 'Approval Unknown (Excluded)', variant: 'warning' },
}

export const FactLookup: React.FC = () => {
  const { isAuthenticated, isAuthLoading, user, permissions } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [selectedDocs, setSelectedDocs] = useState<string[]>([])
  const [registerSearch, setRegisterSearch] = useState('')
  const [registerCategory, setRegisterCategory] = useState<FactCategory | 'all'>('all')
  const [registerStatus, setRegisterStatus] = useState<FactStatus | 'all'>('all')
  const [actionBusyId, setActionBusyId] = useState<string | null>(null)

  const [showExtractModal, setShowExtractModal] = useState(false)
  const [submittingExtract, setSubmittingExtract] = useState(false)
  const [extractForm, setExtractForm] = useState({
    source_document_name: '',
    document_text: '',
    category: 'Conservation' as FactCategory,
    reporting_period: '',
    source_drive_file_id: '',
    source_url: '',
    source_published_at: '',
    source_modified_at: '',
  })

  const canAddFacts = Boolean(
    permissions.canAddFacts || (user?.role && ['admin', 'editor', 'reviewer'].includes(user.role))
  )
  const canApproveFacts = Boolean(
    permissions.canApproveFacts || (user?.role && ['admin', 'reviewer'].includes(user.role))
  )
  const isViewer = user?.role === 'viewer'

  const {
    data: docsData,
    isLoading: docsLoading,
    isError: docsError,
    refetch: refetchDocs,
  } = useQuery({
    queryKey: ['factSourceDocuments'],
    queryFn: () => factsService.getSourceDocuments(),
    enabled: isAuthenticated,
  })

  const {
    data: factsData,
    isLoading: factsLoading,
    isError: factsError,
    refetch: refetchFacts,
  } = useQuery({
    queryKey: ['factsList', registerSearch, registerCategory, registerStatus, isViewer],
    queryFn: () =>
      factsService.getFacts({
        search: registerSearch,
        category: registerCategory,
        approvalStatus: isViewer ? 'approved' : registerStatus,
        page: 1,
        pageSize: 50,
      }),
    enabled: isAuthenticated,
  })

  const approvedDocs = useMemo<FactSourceDocumentSummary[]>(
    () => (docsData?.documents || []).filter(d => d.usable_for_answers),
    [docsData]
  )

  const excludedDocs = useMemo<FactSourceDocumentSummary[]>(
    () => (docsData?.documents || []).filter(d => !d.usable_for_answers),
    [docsData]
  )

  const quickQueries = useMemo<string[]>(() => {
    const prompts: string[] = []
    for (const doc of approvedDocs.slice(0, 3)) {
      const firstPeriod = doc.reporting_periods[0]
      prompts.push(
        firstPeriod
          ? `What does ${doc.source_document_name} report for ${firstPeriod}?`
          : `What does ${doc.source_document_name} state?`
      )
    }
    return prompts
  }, [approvedDocs])

  const toggleDocSelection = (docName: string) => {
    setSelectedDocs(prev =>
      prev.includes(docName) ? prev.filter(item => item !== docName) : [...prev, docName]
    )
  }

  const refreshAllFactData = () => {
    queryClient.invalidateQueries({ queryKey: ['factSourceDocuments'] })
    queryClient.invalidateQueries({ queryKey: ['factsList'] })
    refetchDocs()
    refetchFacts()
  }

  const handleApproveFact = async (fact: FactItem) => {
    setActionBusyId(fact.id)
    try {
      await factsService.approveFact(fact.id, user?.full_name)
      showToast({
        type: 'success',
        title: 'Fact Source Approved',
        message: `"${fact.title}" is now approved for grounded factual answers.`,
      })
      refreshAllFactData()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Approval Blocked',
        message: err?.message || 'Unable to approve this fact record.',
      })
    } finally {
      setActionBusyId(null)
    }
  }

  const handleMarkOutdated = async (fact: FactItem) => {
    setActionBusyId(fact.id)
    try {
      await factsService.markOutdated(fact.id, 'Flagged outdated during archive fact review')
      showToast({
        type: 'info',
        title: 'Marked Outdated',
        message: `"${fact.title}" is excluded from approved factual answers.`,
      })
      refreshAllFactData()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: err?.message || 'Unable to mark fact as outdated.',
      })
    } finally {
      setActionBusyId(null)
    }
  }

  const handleExtractSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmittingExtract(true)
    try {
      const res = await factsService.extractFacts({
        source_document_name: extractForm.source_document_name.trim(),
        document_text: extractForm.document_text.trim(),
        category: extractForm.category,
        reporting_period: extractForm.reporting_period.trim(),
        source_drive_file_id: extractForm.source_drive_file_id.trim() || undefined,
        source_url: extractForm.source_url.trim(),
        source_published_at: extractForm.source_published_at.trim() || undefined,
        source_modified_at: extractForm.source_modified_at.trim() || undefined,
        max_candidates: 5,
      })
      showToast({
        type: 'success',
        title: 'Facts Extracted (Pending Approval)',
        message: `Indexed ${res.extracted_count} candidate statement(s) with verbatim excerpts. A separate reviewer must approve them before use in answers.`,
      })
      setShowExtractModal(false)
      setExtractForm({
        source_document_name: '',
        document_text: '',
        category: 'Conservation',
        reporting_period: '',
        source_drive_file_id: '',
        source_url: '',
        source_published_at: '',
        source_modified_at: '',
      })
      refreshAllFactData()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Fact Extraction Failed',
        message: err?.message || 'Unable to extract and index facts from document text.',
      })
    } finally {
      setSubmittingExtract(false)
    }
  }

  if (isAuthLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-44 rounded-2xl" />
        <Skeleton className="h-64 rounded-2xl" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center max-w-lg mx-auto my-12 space-y-4">
        <Lock className="w-6 h-6 text-slate-500 mx-auto" />
        <h2 className="text-lg font-semibold text-slate-900">Sign in to access Fact Lookup</h2>
        <p className="text-sm text-slate-500">
          Authentication is required to search approved institutional source documents.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Fact Lookup &amp; Approved Sources
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Query selected approved archive documents. Answers return verbatim source attribution,
            excerpts, recorded source dates, and approval statuses—never unapproved guesses.
          </p>
        </div>

        {canAddFacts && (
          <Button
            variant="primary"
            size="sm"
            onClick={() => setShowExtractModal(true)}
            leftIcon={<Plus className="w-4 h-4" />}
          >
            Extract &amp; Index Facts
          </Button>
        )}
      </div>

      {/* Main Layout: Source Document Selector + Grounded Fact Lookup Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Source Documents Registry */}
        <Card className="lg:col-span-1">
          <CardHeader className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-cws-navy" />
              <CardTitle>Source Documents</CardTitle>
            </div>
            {selectedDocs.length > 0 && (
              <button
                type="button"
                onClick={() => setSelectedDocs([])}
                className="text-xs font-medium text-cws-navy hover:underline"
              >
                Clear ({selectedDocs.length})
              </button>
            )}
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-xs text-slate-500">
              Select specific <strong>Approved</strong> documents to scope your question, or leave
              unchecked to search all approved archive sources.
            </p>

            {docsLoading ? (
              <div className="space-y-2">
                {[1, 2, 3].map(i => (
                  <Skeleton key={i} className="h-20 rounded-xl" />
                ))}
              </div>
            ) : docsError ? (
              <Alert variant="error" title="Unable to load source documents">
                Failed to retrieve indexed source documents from backend API.
              </Alert>
            ) : approvedDocs.length === 0 ? (
              <Alert variant="warning" title="No Approved Source Documents">
                No documents are currently approved for factual answering. Queries will return an
                explicit uncertainty response until an authorized reviewer approves sourced facts.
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
                          onChange={() => toggleDocSelection(doc.source_document_name)}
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
                            <span className="text-[11px] text-slate-500">
                              {doc.fact_count} fact{doc.fact_count === 1 ? '' : 's'}
                            </span>
                            {doc.restricted_access && (
                              <Badge variant="danger" size="sm">
                                Restricted Source
                              </Badge>
                            )}
                          </div>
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

            {/* Non-approved excluded documents notice for Staff / Reviewers / Admins */}
            {!isViewer && excludedDocs.length > 0 && (
              <div className="pt-3 border-t border-slate-200 space-y-2">
                <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-amber-800">
                  <ShieldAlert className="w-3.5 h-3.5 text-amber-600" />
                  <span>Excluded from Answers ({excludedDocs.length})</span>
                </div>
                <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                  {excludedDocs.map(doc => {
                    const statusMeta =
                      APPROVAL_BADGE_MAP[doc.approval_status] || APPROVAL_BADGE_MAP.unknown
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
          </CardContent>
        </Card>

        {/* Grounded Fact Search & Evidence-Backed Answers */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-cws-navy" />
                <span>Ask Approved Archive Sources</span>
              </CardTitle>
              <p className="text-xs text-slate-500 mt-0.5">
                Enter ordinary questions or keywords. Answers never fabricate unsupported details
                or cite pending, outdated, or unapproved sources.
              </p>
            </div>
            <Badge variant={selectedDocs.length > 0 ? 'info' : 'neutral'} size="sm">
              {selectedDocs.length > 0
                ? `${selectedDocs.length} Selected`
                : `${approvedDocs.length} Approved Doc${approvedDocs.length === 1 ? '' : 's'}`}
            </Badge>
          </CardHeader>
          <CardContent>
            <FactualAnswerPanel
              selectedDocumentNames={selectedDocs}
              includeVerifiedMedia={selectedDocs.length === 0}
              quickQueries={quickQueries}
            />
          </CardContent>
        </Card>
      </div>

      {/* Indexed Fact Statements & Governance Register */}
      <Card>
        <CardHeader className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <CardTitle>Indexed Facts Register</CardTitle>
            <p className="text-xs text-slate-500 mt-0.5">
              {isViewer
                ? 'Showing formally approved factual records and traceable source excerpts.'
                : 'Inspect indexed facts, supporting excerpts, and approval statuses. Pending, outdated, and unknown facts are excluded from Q&A answers.'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={registerSearch}
                onChange={e => setRegisterSearch(e.target.value)}
                placeholder="Filter facts or source docs..."
                aria-label="Filter indexed facts"
                className="pl-8 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
              />
            </div>
            <select
              aria-label="Filter facts by category"
              value={registerCategory}
              onChange={e => setRegisterCategory(e.target.value as FactCategory | 'all')}
              className="text-xs rounded-xl border border-slate-200 px-2.5 py-1.5 bg-white text-slate-700"
            >
              <option value="all">Category: All</option>
              <option value="Programme">Programme</option>
              <option value="Statistics">Statistics</option>
              <option value="Conservation">Conservation</option>
              <option value="Organisation">Organisation</option>
            </select>
            {!isViewer && (
              <select
                aria-label="Filter facts by approval status"
                value={registerStatus}
                onChange={e => setRegisterStatus(e.target.value as FactStatus | 'all')}
                className="text-xs rounded-xl border border-slate-200 px-2.5 py-1.5 bg-white text-slate-700"
              >
                <option value="all">Status: All</option>
                <option value="approved">Approved</option>
                <option value="pending">Pending Review</option>
                <option value="outdated">Outdated</option>
                <option value="unknown">Unknown</option>
              </select>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {factsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map(i => (
                <Skeleton key={i} className="h-24 rounded-xl" />
              ))}
            </div>
          ) : factsError ? (
            <Alert variant="error" title="Unable to load facts register">
              Failed to load indexed facts from the backend API.
            </Alert>
          ) : !factsData || factsData.items.length === 0 ? (
            <div className="py-10 text-center text-xs text-slate-500">
              No matching indexed facts found for the selected filter criteria.
            </div>
          ) : (
            <div className="space-y-3">
              {factsData.items.map(fact => {
                const statusMeta =
                  APPROVAL_BADGE_MAP[fact.approval_status] || APPROVAL_BADGE_MAP.unknown
                const srcLink = resolveFactSourceLink(fact)
                return (
                  <div
                    key={fact.id}
                    className="p-4 rounded-xl border border-slate-200 bg-white space-y-2.5"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="space-y-0.5 min-w-0">
                        <h3 className="text-sm font-semibold text-slate-900">{fact.title}</h3>
                        <p className="text-xs text-slate-700">{fact.fact_value}</p>
                      </div>
                      <div className="flex items-center gap-1.5 flex-wrap shrink-0">
                        <Badge variant={statusMeta.variant} size="sm">
                          {statusMeta.label}
                        </Badge>
                        <Badge variant="neutral" size="sm">
                          {fact.category}
                        </Badge>
                      </div>
                    </div>

                    {fact.supporting_excerpt && (
                      <div className="text-xs text-slate-600 bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                        <strong>Supporting Excerpt:</strong> "{fact.supporting_excerpt}"
                      </div>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-3 text-[11px] text-slate-500 pt-1 border-t border-slate-100">
                      <div className="flex flex-wrap items-center gap-3">
                        <span>
                          <strong>Source:</strong> {fact.source_document_name}
                        </span>
                        <span>• Period: {fact.reporting_period}</span>
                        <span className="inline-flex items-center gap-1">
                          <Calendar className="w-3 h-3 text-slate-400" />
                          Source Date:{' '}
                          <strong className={fact.source_published_at ? 'text-slate-700' : 'text-amber-700'}>
                            {fact.display_publication_date ||
                              formatDistinctDate(fact.source_published_at)}
                          </strong>
                        </span>
                        {fact.approved_by && (
                          <span className="inline-flex items-center gap-1">
                            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                            Approved by {fact.approved_by}
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        {srcLink.available && srcLink.url ? (
                          <a
                            href={srcLink.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-semibold text-cws-navy hover:underline"
                          >
                            <span>Open Original Source</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        ) : (
                          <span className="text-amber-700 font-medium">
                            Original source unavailable
                          </span>
                        )}

                        {canApproveFacts && fact.approval_status === 'pending' && (
                          <Button
                            variant="primary"
                            size="sm"
                            isLoading={actionBusyId === fact.id}
                            onClick={() => handleApproveFact(fact)}
                          >
                            Approve Source
                          </Button>
                        )}
                        {canApproveFacts && fact.approval_status === 'approved' && (
                          <Button
                            variant="outline"
                            size="sm"
                            isLoading={actionBusyId === fact.id}
                            onClick={() => handleMarkOutdated(fact)}
                          >
                            Mark Outdated
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Extract & Index Facts from Source Document Modal */}
      {canAddFacts && (
        <Modal
          isOpen={showExtractModal}
          onClose={() => setShowExtractModal(false)}
          title="Extract & Index Facts from Source Document"
          description="Indexed statements preserve exact verbatim excerpts and always enter in Pending Review status until approved by an authorized reviewer."
          maxWidth="xl"
        >
          <form onSubmit={handleExtractSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <Input
                label="Source Document Name"
                value={extractForm.source_document_name}
                onChange={e =>
                  setExtractForm({ ...extractForm, source_document_name: e.target.value })
                }
                placeholder="e.g. Bandipur Tiger Survey Monograph 2024"
                required
              />
              <Input
                label="Reporting Period"
                value={extractForm.reporting_period}
                onChange={e =>
                  setExtractForm({ ...extractForm, reporting_period: e.target.value })
                }
                placeholder="e.g. 2024 Survey Season"
                required
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <Select
                label="Category"
                value={extractForm.category}
                onChange={e =>
                  setExtractForm({ ...extractForm, category: e.target.value as FactCategory })
                }
                options={[
                  { value: 'Conservation', label: 'Conservation' },
                  { value: 'Statistics', label: 'Statistics' },
                  { value: 'Programme', label: 'Programme' },
                  { value: 'Organisation', label: 'Organisation' },
                ]}
              />
              <Input
                label="Source Publication Date (optional)"
                value={extractForm.source_published_at}
                onChange={e =>
                  setExtractForm({ ...extractForm, source_published_at: e.target.value })
                }
                placeholder="YYYY-MM-DD (leave blank if unknown)"
              />
              <Input
                label="Google Drive File ID (optional)"
                value={extractForm.source_drive_file_id}
                onChange={e =>
                  setExtractForm({ ...extractForm, source_drive_file_id: e.target.value })
                }
                placeholder="e.g. 1AbCdEfGh..."
              />
            </div>

            <Input
              label="Original Source URL (leave blank if unavailable)"
              value={extractForm.source_url}
              onChange={e => setExtractForm({ ...extractForm, source_url: e.target.value })}
              placeholder="https://drive.google.com/file/d/.../view"
            />

            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-700">
                Source Document Passage / Excerpts
              </label>
              <textarea
                required
                rows={5}
                value={extractForm.document_text}
                onChange={e => setExtractForm({ ...extractForm, document_text: e.target.value })}
                placeholder="Paste verified verbatim sentences from the source document. Each extracted statement is preserved with its exact excerpt and queued in Pending status for reviewer approval."
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-cws-navy/20"
              />
            </div>

            <Alert variant="info">
              Extracted facts start strictly as <strong>Pending Review</strong> and are excluded
              from factual answers until separately approved.
            </Alert>

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" size="sm" onClick={() => setShowExtractModal(false)}>
                Cancel
              </Button>
              <Button type="submit" variant="primary" size="sm" isLoading={submittingExtract}>
                Extract Pending Facts
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}
