import React, { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { factsService } from '../services/facts.service'
import {
  ChevronLeft,
  ExternalLink,
  Edit3,
  ShieldCheck,
  Clock,
  AlertTriangle,
  Calendar,
  FileText,
  User,
  CheckCircle,
  Archive,
} from 'lucide-react'
import { FactStatusBadge } from '../components/facts/FactStatusBadge'
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Alert } from '../components/ui/Alert'
import { Badge } from '../components/ui/Badge'
import { Skeleton } from '../components/ui/Skeleton'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

export const FactDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { user, permissions } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const { data: fact, isLoading, isError } = useQuery({
    queryKey: ['factItem', id],
    queryFn: () => factsService.getFactById(id!),
    enabled: Boolean(id),
  })

  const approveMutation = useMutation({
    mutationFn: () => factsService.approveFact(id!, user.name),
    onSuccess: updated => {
      queryClient.setQueryData(['factItem', id], updated)
      queryClient.invalidateQueries({ queryKey: ['facts'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'success',
        title: 'Institutional Fact Approved',
        message: `Sign-off granted for "${updated.title}". Verified for public and scientific use.`,
      })
    },
    onError: err => {
      showToast({
        type: 'error',
        title: 'Approval Error',
        message: err instanceof Error ? err.message : 'Unable to approve fact',
      })
    },
  })

  const markOutdatedMutation = useMutation({
    mutationFn: () => factsService.markFactOutdated(id!, user.name),
    onSuccess: updated => {
      queryClient.setQueryData(['factItem', id], updated)
      queryClient.invalidateQueries({ queryKey: ['facts'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'info',
        title: 'Marked Outdated',
        message: `Status updated to Outdated for "${updated.title}".`,
      })
    },
    onError: err => {
      showToast({
        type: 'error',
        title: 'Update Error',
        message: err instanceof Error ? err.message : 'Unable to update status',
      })
    },
  })

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-64 rounded-2xl" />
      </div>
    )
  }

  if (isError || !fact) {
    return (
      <div className="bg-white rounded-xl border border-cws-border p-12 text-center space-y-4">
        <h3 className="text-base font-semibold text-cws-navy">Fact record not found</h3>
        <p className="text-xs text-cws-text-secondary">
          The requested institutional record does not exist or has been removed.
        </p>
        <Button variant="outline" size="sm" onClick={() => navigate('/facts')}>
          Return to Approved Facts Register
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Top Navigation */}
      <div className="flex items-center justify-between">
        <Link
          to="/facts"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-cws-navy hover:text-cws-green transition-colors"
        >
          <ChevronLeft className="w-4 h-4" />
          <span>Back to Approved Facts</span>
        </Link>

        <div className="flex items-center gap-2">
          {permissions.canAddFacts && (
            <Button
              variant="outline"
              size="sm"
              leftIcon={<Edit3 className="w-3.5 h-3.5" />}
              onClick={() => navigate(`/facts/${fact.id}/edit`)}
            >
              Edit Fact
            </Button>
          )}

          {fact.source_url && (
            <a
              href={fact.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cws-navy text-white text-xs font-semibold hover:bg-cws-navy-700 transition-colors shadow-subtle"
            >
              <span>Open Source Document</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
        </div>
      </div>

      {/* Status Warning Alert if Pending or Outdated */}
      {fact.approval_status === 'pending' && (
        <Alert variant="warning" title="Institutional Fact Awaiting Approval">
          This record has been submitted by an editor and is currently awaiting verification by a
          designated CWS scientist or outreach reviewer. Do not use this figure in external
          communications until approval is granted.
        </Alert>
      )}

      {fact.approval_status === 'outdated' && (
        <Alert variant="warning" title="Information Flagged as Outdated">
          This information belongs to a past reporting period and has been superseded by newer
          published findings or programme phases. Please refer to current active records.
        </Alert>
      )}

      {/* Main Fact Card */}
      <div className="bg-white rounded-2xl border border-cws-border shadow-card overflow-hidden">
        {/* Header */}
        <div className="p-6 border-b border-cws-borderSubtle bg-slate-50/50 space-y-3">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <Badge variant="info" size="md">
              {fact.category}
            </Badge>
            <FactStatusBadge status={fact.approval_status} size="md" />
          </div>

          <h1 className="text-xl sm:text-2xl font-bold text-cws-navy leading-tight">
            {fact.title}
          </h1>

          <div className="flex items-center gap-4 text-xs text-cws-text-muted flex-wrap">
            <span className="flex items-center gap-1 font-semibold text-slate-700">
              <Calendar className="w-4 h-4 text-slate-400" />
              Reporting Period: {fact.reporting_period}
            </span>
            <span>•</span>
            <span>Record ID: {fact.id}</span>
          </div>
        </div>

        {/* Content Body */}
        <div className="p-6 space-y-6">
          {/* Primary Statistic / Information Box */}
          <div className="p-5 rounded-xl bg-cws-navy-50/50 border border-cws-navy-200">
            <span className="text-xs font-bold text-cws-navy uppercase tracking-wider block mb-1">
              Approved Value & Information Statement
            </span>
            <p className="text-base sm:text-lg font-semibold text-cws-navy leading-relaxed">
              {fact.fact_value}
            </p>
          </div>

          {/* Contextual Description */}
          <div>
            <h4 className="text-xs font-bold text-cws-text-primary uppercase tracking-wider mb-1.5">
              Scope & Programme Context
            </h4>
            <p className="text-sm text-cws-text-secondary leading-relaxed">
              {fact.description}
            </p>
          </div>

          {/* Exact Source Reference */}
          <div className="p-4 rounded-xl bg-slate-50 border border-cws-border space-y-2">
            <h4 className="text-xs font-bold text-cws-navy uppercase tracking-wider flex items-center gap-1.5">
              <FileText className="w-4 h-4 text-cws-green" />
              <span>Verifiable Source Reference</span>
            </h4>
            <p className="text-sm font-semibold text-cws-navy">
              {fact.source_document_name}
            </p>
            {fact.source_drive_file_id && (
              <p className="text-xs font-mono text-slate-500">
                Google Drive File ID: {fact.source_drive_file_id}
              </p>
            )}
            {fact.source_url && (
              <a
                href={fact.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs font-semibold text-cws-green hover:underline pt-1"
              >
                <span>Access original source document in Google Drive</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            )}
          </div>

          {/* Approval Sign-off Metadata */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 border-t border-cws-borderSubtle text-xs">
            <div>
              <span className="text-cws-text-muted font-medium block">Approved By</span>
              <p className="font-semibold text-cws-navy mt-0.5">
                {fact.approved_by || 'Pending authorised sign-off'}
              </p>
            </div>
            <div>
              <span className="text-cws-text-muted font-medium block">Approval Timestamp</span>
              <p className="font-semibold text-cws-navy mt-0.5">
                {fact.approved_at ? fact.approved_at.substring(0, 10) : 'Not approved yet'}
              </p>
            </div>
            <div>
              <span className="text-cws-text-muted font-medium block">Last Reviewed</span>
              <p className="font-semibold text-cws-navy mt-0.5">
                {fact.last_reviewed_at ? fact.last_reviewed_at.substring(0, 10) : 'Initial entry'}
              </p>
            </div>
          </div>
        </div>

        {/* Action Bar (Reviewers & Admins can approve / mark outdated) */}
        {permissions.canApproveFacts && (
          <div className="p-4 bg-slate-50 border-t border-cws-border flex items-center justify-between flex-wrap gap-3">
            <span className="text-xs text-cws-text-muted">
              Authorised reviewer action panel ({user.name})
            </span>

            <div className="flex items-center gap-2">
              {fact.approval_status !== 'outdated' && (
                <Button
                  variant="outline"
                  size="sm"
                  isLoading={markOutdatedMutation.isPending}
                  onClick={() => markOutdatedMutation.mutate()}
                  leftIcon={<Archive className="w-3.5 h-3.5" />}
                >
                  Mark as Outdated
                </Button>
              )}

              {fact.approval_status !== 'approved' && (
                <Button
                  variant="secondary"
                  size="sm"
                  isLoading={approveMutation.isPending}
                  onClick={() => approveMutation.mutate()}
                  leftIcon={<CheckCircle className="w-3.5 h-3.5" />}
                >
                  Sign Off & Approve Fact
                </Button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
