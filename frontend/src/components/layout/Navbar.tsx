import React, { useState } from 'react'
import { NavLink, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Search,
  Menu,
  X,
  RefreshCw,
  CheckCircle2,
  ChevronDown,
  User as UserIcon,
  LogOut,
  HardDrive,
} from 'lucide-react'
import { cn } from '../../utils/cn'
import { useAuth, KNOWN_PERSONAS } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { dashboardService } from '../../services/dashboard.service'
import { driveService } from '../../services/drive.service'
import { UserRole } from '../../types/user'

interface NavbarProps {
  onOpenGlobalSearch: () => void
}

export const Navbar: React.FC<NavbarProps> = ({ onOpenGlobalSearch }) => {
  const { user, permissions, setRole, switchUserPersona, logout } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [roleDropdownOpen, setRoleDropdownOpen] = useState(false)

  // Fetch live counts for subtle notification badges
  const { data: stats } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => dashboardService.getStats(),
    refetchInterval: 5000,
  })

  // Drive sync mutation
  const syncMutation = useMutation({
    mutationFn: () => driveService.triggerSync(),
    onSuccess: () => {
      showToast({
        type: 'success',
        title: 'Google Drive Synchronised',
        message: 'Scanned CWS archive. Metadata index updated.',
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
    { to: '/dashboard', label: 'Dashboard', shortLabel: 'Dashboard' },
    { to: '/media', label: 'Media Library', shortLabel: 'Media' },
    { to: '/drive', label: 'Google Drive', shortLabel: 'Drive' },
    {
      to: '/ai-review',
      label: 'AI Tag Review',
      shortLabel: 'AI Review',
      badge: stats?.pending_reviews ? stats.pending_reviews : undefined,
    },
    {
      to: '/facts',
      label: 'Approved Facts',
      shortLabel: 'Facts',
      badge: stats?.facts_awaiting_approval ? stats.facts_awaiting_approval : undefined,
      badgeColor: 'warning',
    },
    { to: '/activity', label: 'Activity Log', shortLabel: 'Activity' },
    { to: '/settings', label: 'Settings', shortLabel: 'Settings' },
  ]

  const roleLabels: Record<UserRole, string> = {
    admin: 'Admin',
    reviewer: 'Reviewer',
    editor: 'Editor',
    viewer: 'Viewer',
  }

  return (
    <header className="sticky top-0 z-40 bg-white border-b border-slate-200/80 shadow-[0_2px_10px_-3px_rgba(16,43,70,0.05)] select-none">
      <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-2 xl:gap-4">
        {/* Left: Brand Identity & Floral Emblem */}
        <Link
          to="/dashboard"
          className="flex items-center gap-2.5 shrink-0 group py-1"
        >
          {/* Stylized 6-petal rosette emblem matching the reference design */}
          <div className="w-7 h-7 sm:w-8 sm:h-8 flex items-center justify-center shrink-0 transition-transform group-hover:scale-105 duration-200">
            <svg viewBox="0 0 24 24" className="w-full h-full text-cws-navy fill-current">
              <circle cx="12" cy="6.2" r="2.8" />
              <circle cx="17" cy="9.1" r="2.8" />
              <circle cx="17" cy="14.9" r="2.8" />
              <circle cx="12" cy="17.8" r="2.8" />
              <circle cx="7" cy="14.9" r="2.8" />
              <circle cx="7" cy="9.1" r="2.8" />
              <circle cx="12" cy="12" r="2.2" fill="#F2C94C" />
            </svg>
          </div>

          <div className="flex items-center gap-1.5 whitespace-nowrap leading-none">
            <span className="font-extrabold text-cws-navy text-base sm:text-lg tracking-tight whitespace-nowrap">
              CWS SMART ARCHIVE
            </span>
          </div>
        </Link>

        {/* Center: Navigation Links — Responsive Labels and Compact Spacing */}
        <nav className="hidden lg:flex items-center gap-1 xl:gap-2.5 2xl:gap-5 h-full">
          {navLinks.map(link => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) =>
                cn(
                  'h-16 flex items-center text-xs xl:text-sm font-medium transition-colors relative whitespace-nowrap leading-none px-2 xl:px-2.5',
                  isActive
                    ? 'text-cws-navy font-semibold'
                    : 'text-slate-600 hover:text-cws-navy'
                )
              }
            >
              {({ isActive }) => (
                <div className="flex items-center gap-1.5 whitespace-nowrap">
                  <span className="whitespace-nowrap hidden 2xl:inline">{link.label}</span>
                  <span className="whitespace-nowrap 2xl:hidden">{link.shortLabel}</span>
                  {link.badge !== undefined && (
                    <span
                      className={cn(
                        'text-[10px] font-bold px-1.5 py-0.5 rounded-full leading-none shrink-0 inline-flex items-center justify-center',
                        link.badgeColor === 'warning'
                          ? 'bg-amber-100 text-amber-800 border border-amber-200'
                          : 'bg-cws-yellow/30 text-cws-navy border border-cws-yellow/50'
                      )}
                    >
                      {link.badge}
                    </span>
                  )}
                  {/* Subtle active underline at the bottom border of header */}
                  {isActive && (
                    <span className="absolute bottom-0 left-1 right-1 h-[2.5px] bg-cws-navy rounded-t-full" />
                  )}
                </div>
              )}
            </NavLink>
          ))}
        </nav>

        {/* Right Section: Quick Search, Role Switcher & Dark Capsule Pill CTA */}
        <div className="hidden sm:flex items-center gap-1.5 xl:gap-2.5 shrink-0">
          {/* Quick Search Trigger Pill */}
          <button
            onClick={onOpenGlobalSearch}
            className="flex items-center gap-1.5 px-2.5 xl:px-3 py-1.5 rounded-full border border-slate-200 bg-slate-50 text-xs text-slate-500 hover:bg-slate-100 hover:text-cws-navy hover:border-slate-300 transition-all shadow-xs shrink-0 whitespace-nowrap"
            title="Global Search across Media and Approved Facts"
          >
            <Search className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span className="whitespace-nowrap hidden xl:inline">Search archive</span>
            <kbd className="hidden xl:inline-flex text-[10px] bg-white border border-slate-200 px-1 py-0.5 rounded text-slate-400 font-sans leading-none ml-0.5">
              ⌘K
            </kbd>
          </button>

          {/* User Profile & Role Dropdown Pill */}
          <div className="relative shrink-0">
            <button
              onClick={() => setRoleDropdownOpen(!roleDropdownOpen)}
              className="flex items-center gap-2 px-2.5 py-1.5 rounded-full bg-slate-100 hover:bg-slate-200/80 text-xs font-semibold text-slate-800 transition-colors shrink-0 whitespace-nowrap border border-slate-200/60"
              title="User Account & Role Profile"
            >
              <div className="w-5 h-5 rounded-full bg-cws-green text-white text-[10px] font-bold flex items-center justify-center shrink-0">
                {user.avatarInitials}
              </div>
              <span className="whitespace-nowrap hidden sm:inline max-w-[120px] truncate">{user.name}</span>
              <span className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded-md bg-white border border-slate-200 text-slate-600 font-bold">
                {roleLabels[user.role]}
              </span>
              <ChevronDown className="w-3 h-3 text-slate-400 shrink-0" />
            </button>

            {roleDropdownOpen && (
              <div
                className="absolute right-0 mt-2 w-64 bg-white rounded-xl shadow-elevated border border-slate-200 py-2 z-50 animate-in fade-in zoom-in-95 duration-100 text-left"
                onMouseLeave={() => setRoleDropdownOpen(false)}
              >
                {/* Profile header */}
                <div className="px-3.5 py-2 border-b border-slate-100">
                  <div className="font-bold text-slate-900 text-sm leading-tight">{user.name}</div>
                  <div className="text-xs text-slate-500 truncate">{user.email}</div>
                  <div className="mt-1 flex items-center gap-1.5 text-[11px] text-slate-400">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                    <span>{user.organisation || 'Centre for Wildlife Studies (CWS)'}</span>
                  </div>
                </div>

                {/* Account Navigation */}
                <div className="py-1 border-b border-slate-100">
                  <Link
                    to="/settings"
                    onClick={() => setRoleDropdownOpen(false)}
                    className="flex items-center gap-2 px-3.5 py-1.5 text-xs text-slate-700 hover:bg-slate-50 transition-colors font-medium"
                  >
                    <UserIcon className="w-3.5 h-3.5 text-slate-400" />
                    <span>Profile & Account Settings</span>
                  </Link>
                  <Link
                    to="/drive"
                    onClick={() => setRoleDropdownOpen(false)}
                    className="flex items-center gap-2 px-3.5 py-1.5 text-xs text-slate-700 hover:bg-slate-50 transition-colors font-medium"
                  >
                    <HardDrive className="w-3.5 h-3.5 text-slate-400" />
                    <span>Google Drive Connection</span>
                  </Link>
                </div>

                {/* Switch Persona Section */}
                <div className="px-3.5 pt-2 pb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  Switch User Persona
                </div>
                {KNOWN_PERSONAS.map(p => (
                  <button
                    key={p.id}
                    onClick={() => {
                      switchUserPersona(p)
                      setRoleDropdownOpen(false)
                      showToast({
                        type: 'info',
                        title: 'Persona Switched',
                        message: `Now logged in as ${p.name} (${p.role.toUpperCase()})`,
                      })
                    }}
                    className={cn(
                      'w-full text-left px-3.5 py-1.5 text-xs font-medium flex items-center justify-between transition-colors whitespace-nowrap',
                      user.id === p.id
                        ? 'bg-cws-green/10 text-cws-green font-bold'
                        : 'text-slate-700 hover:bg-slate-50'
                    )}
                  >
                    <div className="flex items-center gap-2 truncate">
                      <span className="w-4 h-4 rounded-full bg-slate-200 text-slate-700 text-[9px] font-bold flex items-center justify-center shrink-0">
                        {p.avatarInitials}
                      </span>
                      <span className="truncate">{p.name}</span>
                    </div>
                    <span className="text-[10px] text-slate-400 uppercase font-semibold shrink-0 ml-2">{p.role}</span>
                  </button>
                ))}

                {/* Logout */}
                <div className="pt-1.5 mt-1 border-t border-slate-100 px-1">
                  <button
                    onClick={() => {
                      logout()
                      setRoleDropdownOpen(false)
                      showToast({
                        type: 'info',
                        title: 'Logged Out',
                        message: 'Signed out of administrator session.',
                      })
                    }}
                    className="w-full flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold text-rose-600 hover:bg-rose-50 transition-colors"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    <span>Sign Out</span>
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Dark Capsule Pill CTA Button — Matching 'Request A Demo' in reference image */}
          {permissions.canSyncDrive ? (
            <button
              onClick={() => syncMutation.mutate()}
              disabled={syncMutation.isPending}
              className="inline-flex items-center justify-center gap-1.5 rounded-full bg-cws-navy hover:bg-cws-navy-900 text-white text-xs sm:text-sm font-semibold px-3.5 xl:px-4 py-1.5 xl:py-2 transition-all shadow-subtle hover:shadow-card active:scale-98 disabled:opacity-50 shrink-0 whitespace-nowrap"
            >
              <RefreshCw
                className={`w-3.5 h-3.5 text-cws-yellow shrink-0 ${syncMutation.isPending ? 'animate-spin' : ''}`}
              />
              <span className="whitespace-nowrap">
                {syncMutation.isPending ? 'Syncing...' : 'Sync Drive'}
              </span>
            </button>
          ) : (
            <Link
              to="/media"
              className="inline-flex items-center justify-center gap-1.5 rounded-full bg-cws-navy hover:bg-cws-navy-900 text-white text-xs sm:text-sm font-semibold px-3.5 xl:px-4 py-1.5 xl:py-2 transition-all shadow-subtle hover:shadow-card active:scale-98 shrink-0 whitespace-nowrap"
            >
              <span className="whitespace-nowrap">Explore Archive</span>
            </Link>
          )}
        </div>

        {/* Mobile Controls */}
        <div className="flex items-center gap-1.5 lg:hidden shrink-0">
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

      {/* Mobile Drawer Menu */}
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
                    'flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-colors whitespace-nowrap',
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
                    'py-1.5 rounded-lg font-semibold text-center capitalize transition-colors whitespace-nowrap',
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
                className="w-full flex items-center justify-center gap-2 rounded-full bg-cws-navy text-white text-xs font-semibold py-2.5 mt-2 whitespace-nowrap"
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
