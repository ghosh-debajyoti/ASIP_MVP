import React from 'react'
import { Link } from 'react-router-dom'

interface AuthCardLayoutProps {
  title: string
  subtitle: string
  children: React.ReactNode
}

export const AuthCardLayout: React.FC<AuthCardLayoutProps> = ({
  title,
  subtitle,
  children,
}) => {
  return (
    <div className="min-h-screen bg-[#F8FAFC] flex flex-col items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center text-center space-y-2">
          <div className="w-10 h-10 rounded-xl bg-cws-navy flex items-center justify-center shadow-subtle">
            <svg viewBox="0 0 24 24" className="w-6 h-6 text-white fill-current">
              <circle cx="12" cy="6.2" r="2.6" />
              <circle cx="17" cy="9.1" r="2.6" />
              <circle cx="17" cy="14.9" r="2.6" />
              <circle cx="12" cy="17.8" r="2.6" />
              <circle cx="7" cy="14.9" r="2.6" />
              <circle cx="7" cy="9.1" r="2.6" />
              <circle cx="12" cy="12" r="2" fill="#F2C94C" />
            </svg>
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">{title}</h1>
            <p className="text-xs text-slate-500 mt-1">{subtitle}</p>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 shadow-card p-6 sm:p-7 space-y-5">
          {children}
        </div>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-1.5 sm:gap-3 text-[11px] text-slate-400">
          <span>CWS SMART ARCHIVE · Centre for Wildlife Studies</span>
          <span className="hidden sm:inline">·</span>
          <Link to="/privacy-policy" className="hover:text-slate-600 underline transition-colors">
            Privacy Policy
          </Link>
        </div>
      </div>
    </div>
  )
}
