import React from 'react'
import { Info, ExternalLink } from 'lucide-react'
import { Link } from 'react-router-dom'

export const DemoBanner: React.FC = () => {
  return (
    <aside aria-label="Demonstration mode notice" className="bg-cws-navy-900 text-cws-navy-100 text-xs py-2 border-b border-cws-navy-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1 bg-cws-yellow/20 text-cws-yellow px-2 py-0.5 rounded font-medium border border-cws-yellow/30 text-[11px] uppercase tracking-wider">
            Demo Mode
          </span>
          <span className="text-slate-300">
            Showing demonstration data for MVP workflow evaluation. No live Google Drive credentials required.
          </span>
        </div>
        <div className="flex items-center gap-3 text-slate-300">
          <span className="hidden md:inline text-slate-400">
            Core Principle: Original Google Drive files are never modified.
          </span>
          <Link
            to="/settings"
            className="inline-flex items-center gap-1 text-cws-yellow hover:underline font-medium"
          >
            <span>Integration settings</span>
            <ExternalLink className="w-3 h-3" />
          </Link>
        </div>
      </div>
    </aside>
  )
}
