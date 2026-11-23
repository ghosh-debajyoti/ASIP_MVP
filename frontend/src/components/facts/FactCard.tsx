import React from 'react'
import { Link } from 'react-router-dom'
import { FactItem } from '../../types/facts'
import { FactStatusBadge } from './FactStatusBadge'
import { ExternalLink, Calendar, FileText, ChevronRight } from 'lucide-react'
import { Badge } from '../ui/Badge'

interface FactCardProps {
  fact: FactItem
}

export const FactCard: React.FC<FactCardProps> = ({ fact }) => {
  return (
    <div className="bg-white rounded-xl border border-cws-border p-5 hover:shadow-card hover:border-cws-navy-300 transition-all flex flex-col justify-between space-y-4 group">
      <div className="space-y-3">
        {/* Header: Category & Status */}
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <Badge variant="info" size="sm">
            {fact.category}
          </Badge>
          <FactStatusBadge status={fact.approval_status} size="sm" />
        </div>

        {/* Title */}
        <h4 className="text-base font-semibold text-cws-navy group-hover:text-cws-green transition-colors leading-snug">
          <Link to={`/facts/${fact.id}`}>{fact.title}</Link>
        </h4>

        {/* Primary Value / Statistic Highlight Box */}
        <div className="p-3 bg-slate-50 rounded-lg border border-cws-borderSubtle">
          <p className="text-sm font-semibold text-cws-text-primary leading-relaxed">
            {fact.fact_value}
          </p>
        </div>

        {/* Description context */}
        <p className="text-xs text-cws-text-secondary line-clamp-2 leading-relaxed">
          {fact.description}
        </p>
      </div>

      {/* Footer: Reporting Period & Source document */}
      <div className="space-y-2 pt-3 border-t border-cws-borderSubtle text-xs text-cws-text-muted">
        <div className="flex items-center gap-1.5">
          <Calendar className="w-3.5 h-3.5 text-slate-400 shrink-0" />
          <span className="font-medium text-slate-700">Period:</span>
          <span>{fact.reporting_period}</span>
        </div>

        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 truncate max-w-[240px]" title={fact.source_document_name}>
            <FileText className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className="truncate">{fact.source_document_name}</span>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {fact.source_url && (
              <a
                href={fact.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-slate-400 hover:text-cws-navy p-1"
                title="Open Source in Google Drive"
              >
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            )}
            <Link
              to={`/facts/${fact.id}`}
              className="text-cws-navy hover:text-cws-green font-semibold flex items-center gap-0.5"
            >
              <span>View</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
