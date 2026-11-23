import React, { useState } from 'react'
import { NavLink, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Search,
  Menu,
  X,
  RefreshCw,
  Cloud,
  CheckCircle2,
  Clock,
  ShieldCheck,
  UserCheck,
  Edit3,
  Eye,
  ChevronDown,
} from 'lucide-react'
import { cn } from '../../utils/cn'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { dashboardService } from '../../services/dashboard.service'
import { driveService } from '../../services/drive.service'
import { UserRole } from '../../types/user'

interface NavbarProps {
  onOpenGlobalSearch: () => void
}

export const Navbar: React.FC<NavbarProps> = ({ onOpenGlobalSearch }) => {
  const { user, permissions, setRole } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [roleDropdownOpen, setRoleDropdownOpen] = useState(false)

  // Fetch pending review counts for subtle badges
  const { data: stats } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => dashboardService.getStats(),
    refetchInterval: 5000,
  })

  // Drive sync mutation for the right CTA pill button
  const syncMutation = useMutation({
    mutationFn: () => driveService.triggerSync(),
    onSuccess: () => {
      showToast({
        type: 'success',
        title: 'Google Drive Synchronised',
        message: 'Successfully scanned media archive. Metadata index updated.',
      })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      queryClient.invalidateQueries({ queryKey: ['driveSyncStatus'] })
      queryClient.invalidateQueries({ queryKey: ['media'] })
      queryClient.invalidateQueries({ queryKey: ['activity'] })
    },
    onError: err => {
      showToast({
        type: 'error',
        title: 'Sync Failed',
        message: err instanceof Error ? err.message : 'Unable to connect to Google Drive',
      })
    },
  })

  const navLinks = [
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/media', label: 'Media Library' },
    {
      to: '/ai-review',
      label: 'AI Tag Review',
      badge: stats?.pending_reviews ? stats.pending_reviews : undefined,
    },
    {
      to: '/facts',
      label: 'Approved Facts',
      badge: stats?.facts_awaiting_approval ? stats.facts_awaiting_approval : undefined,
      badgeColor: 'warning',
    },
    { to: '/activity', label: 'Activity Log' },
    { to: '/settings', label: 'Settings' },
  ]

  const roleLabels: Record<UserRole, string> = {
    admin: 'Admin',
    reviewer: 'Reviewer',
    editor: 'Editor',
    viewer: 'Viewer',
  }

  return (
    <header className="sticky top-0 z-40 bg-white border-b border-slate-100 shadow-[0_2px_12px_-4px_rgba(16,43,70,0.06)] transition-all">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-18 flex items-center justify-between gap-4">
        {/* Left: WellBridge-inspired Floral Rosette Logo & Brand */}
        <Link to="/dashboard" className="flex items-center gap-2.5 shrink-0 group select-none">
          {/* Stylized 6-petal rosette emblem matching the reference design */}
          <div className="relative w-8 h-8 flex items-center justify-center transition-transform group-hover:scale-105 duration-200">
            <svg viewBox="0 0 24 24" className="w-7 h-7 text-cws-navy fill-current">
              {/* 6 radial petals */}
              <circle cx="12" cy="6.2" r="2.8" />
              <circle cx="17" cy="9.1" r="2.8" />
              <circle cx="17" cy="14.9" r="2.8" />
              <circle cx="12" cy="17.8" r="2.8" />
              <circle cx="7" cy="14.9" r="2.8" />
              <circle cx="7" cy="9.1" r="2.8" />
              {/* Golden conservation center */}
              <circle cx="12" cy="12" r="2.2" fill="#F2C94C" />
            </svg>
          </div>

          <div className="leading-tight">
            <div className="flex items-center gap-1.5 font-bold text-cws-navy text-lg tracking-tight">
              <span>Find Anything</span>
              <span className="text-cws-green font-extrabold text-sm px-1.5 py-0.5 rounded-md bg-cws-green/10 border border-cws-green/20">
                CWS
              </span>
            </div>
          </div>
        </Link>

        {/* Center/Right: Navigation Links matching reference design */}
        <nav className="hidden lg:flex items-center gap-7">
          {navLinks.map(link => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) =>
                cn(
                  'text-sm font-medium transition-colors relative py-1 flex items-center gap-1.5',
                  isActive
                    ? 'text-cws-navy font-semibold'
                    : 'text-slate-600 hover:text-cws-navy'
                )
              }
            >
              {({ isActive }) => (
                <>
                  <span>{link.label}</span>
                  {link.badge !== undefined && (
                    <span
                      className={cn(
                        'text-[10px] font-bold px-1.5 py-0.2 rounded-full leading-tight',
                        link.badgeColor === 'warning'
                          ? 'bg-amber-100 text-amber-800 border border-amber-200'
                          : 'bg-cws-yellow/30 text-cws-navy border border-cws-yellow/50'
                      )}
                    >
                      {link.badge}
                    </span>
                  )}
                  {/* Subtle active underline pill indicator */}
                  {isActive && (
                    <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-cws-navy rounded-full" />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {/* Right Section: Search Trigger & Dark Capsule Pill CTA Button */}
        <div className="hidden sm:flex items-center gap-3">
          {/* Quick Search Trigger Pill */}
          <button
            onClick={onOpenGlobalSearch}
            className="flex items-center gap-2 px-3 py-1.5 rounded-full border border-slate-200 bg-slate-50 text-xs text-slate-500 hover:bg-slate-100 hover:text-cws-navy hover:border-slate-300 transition-all shadow-xs"
            title="Global Search across Media and Approved Facts"
          >
            <Search className="w-3.5 h-3.5 text-slate-400" />
            <span className="hidden md:inline">Search archive</span>
            <kbd className="hidden lg:inline-flex text-[10px] bg-white border border-slate-200 px-1 py-0.5 rounded text-slate-500 font-sans">
              ⌘K
            </kbd>
          </button>

          {/* Role Persona Switcher Pill */}
          <div className="relative">
            <button
              onClick={() => setRoleDropdownOpen(!roleDropdownOpen)}
              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-full bg-slate-100 hover:bg-slate-200/80 text-xs font-semibold text-slate-700 transition-colors"
              title="Switch role persona for testing"
            >
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              <span>{roleLabels[user.role]}</span>
              <ChevronDown className="w-3 h-3 text-slate-400" />
            </button>

            {roleDropdownOpen && (
              <div
                className="absolute right-0 mt-2 w-44 bg-white rounded-xl shadow-elevated border border-slate-200 py-1.5 z-50 animate-in fade-in zoom-in-95 duration-100"
                onMouseLeave={() => setRoleDropdownOpen(false)}
              >
                <div className="px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400 border-b border-slate-100">
                  Select Role Persona
                </div>
                {(['admin', 'reviewer', 'editor', 'viewer'] as UserRole[]).map(r => (
                  <button
                    key={r}
                    onClick={() => {
                      setRole(r)
                      setRoleDropdownOpen(false)
                      showToast({
                        type: 'info',
                        title: 'Persona Changed',
                        message: `Active persona switched to ${r.toUpperCase()}`,
                      })
                    }}
                    className={cn(
                      'w-full text-left px-3 py-1.5 text-xs font-medium flex items-center justify-between transition-colors',
                      user.role === r
                        ? 'bg-cws-green/10 text-cws-green font-bold'
                        : 'text-slate-700 hover:bg-slate-50'
                    )}
                  >
                    <span className="capitalize">{r}</span>
                    {user.role === r && <CheckCircle2 className="w-3.5 h-3.5 text-cws-green" />}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Distinct Dark Capsule Pill CTA Button — Matching 'Request A Demo' in reference image */}
          {permissions.canSyncDrive ? (
            <button
              onClick={() => syncMutation.mutate()}
              disabled={syncMutation.isPending}
              className="inline-flex items-center gap-2 rounded-full bg-cws-navy hover:bg-cws-navy-900 text-white text-xs sm:text-sm font-semibold px-4 sm:px-5 py-2 transition-all shadow-subtle hover:shadow-card active:scale-98 disabled:opacity-50"
            >
              <RefreshCw
                className={`w-3.5 h-3.5 text-cws-yellow ${syncMutation.isPending ? 'animate-spin' : ''}`}
              />
              <span>{syncMutation.isPending ? 'Syncing...' : 'Sync Drive'}</span>
            </button>
          ) : (
            <Link
              to="/media"
              className="inline-flex items-center gap-2 rounded-full bg-cws-navy hover:bg-cws-navy-900 text-white text-xs sm:text-sm font-semibold px-4 sm:px-5 py-2 transition-all shadow-subtle hover:shadow-card active:scale-98"
            >
              <span>Explore Archive</span>
            </Link>
          )}
        </div>

        {/* Mobile Hamburger Button */}
        <div className="flex items-center gap-2 lg:hidden">
          <button
            onClick={onOpenGlobalSearch}
            className="p-2 text-slate-500 hover:text-cws-navy rounded-lg"
            aria-label="Search"
          >
            <Search className="w-5 h-5" />
          </button>
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 text-slate-700 hover:bg-slate-100 rounded-lg transition-colors"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Mobile Drawer Navigation */}
      {mobileMenuOpen && (
        <div className="lg:hidden border-t border-slate-100 bg-white px-4 pt-3 pb-6 space-y-3 shadow-elevated animate-in slide-in-from-top-2 duration-150">
          <div className="space-y-1">
            {navLinks.map(link => (
              <NavLink
                key={link.to}
                to={link.to}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  cn(
                    'flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-cws-navy text-white font-semibold'
                      : 'text-slate-700 hover:bg-slate-50'
                  )
                }
              >
                <span>{link.label}</span>
                {link.badge !== undefined && (
                  <span className="text-xs px-2 py-0.5 rounded-full bg-cws-yellow text-cws-navy font-bold">
                    {link.badge}
                  </span>
                )}
              </NavLink>
            ))}
          </div>

          <div className="pt-3 border-t border-slate-100 space-y-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 px-1">
              Test Role Persona
            </div>
            <div className="grid grid-cols-4 gap-1 text-xs">
              {(['admin', 'reviewer', 'editor', 'viewer'] as UserRole[]).map(r => (
                <button
                  key={r}
                  onClick={() => {
                    setRole(r)
                    setMobileMenuOpen(false)
                  }}
                  className={cn(
                    'py-1.5 rounded-lg font-semibold text-center capitalize transition-colors',
                    user.role === r
                      ? 'bg-cws-green text-white'
                      : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                  )}
                >
                  {r}
                </button>
              ))}
            </div>

            {permissions.canSyncDrive && (
              <button
                onClick={() => {
                  syncMutation.mutate()
                  setMobileMenuOpen(false)
                }}
                disabled={syncMutation.isPending}
                className="w-full flex items-center justify-center gap-2 rounded-full bg-cws-navy text-white text-xs font-semibold py-2.5 mt-2"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${syncMutation.isPending ? 'animate-spin' : ''}`} />
                <span>{syncMutation.isPending ? 'Syncing...' : 'Sync Google Drive'}</span>
              </button>
            )}
          </div>
        </div>
      )}
    </header>
  )
}
