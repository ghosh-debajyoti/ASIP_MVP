import React from 'react'
import { NavLink, Link } from 'react-router-dom'
import {
  LayoutDashboard,
  Image as ImageIcon,
  BookOpen,
  Settings,
  User as UserIcon,
  Search,
  LogOut,
  X,
} from 'lucide-react'
import { cn } from '../../utils/cn'
import { useAuth } from '../../context/AuthContext'

interface SidebarProps {
  isMobileOpen: boolean
  onCloseMobile: () => void
  onOpenGlobalSearch: () => void
}

const PRIMARY_NAV_ITEMS = [
  {
    to: '/dashboard',
    label: 'Dashboard',
    icon: LayoutDashboard,
  },
  {
    to: '/media',
    label: 'Media Library',
    icon: ImageIcon,
  },
  {
    to: '/facts',
    label: 'Fact Lookup',
    icon: BookOpen,
  },
  {
    to: '/settings',
    label: 'Settings',
    icon: Settings,
  },
  {
    to: '/profile',
    label: 'My Account',
    icon: UserIcon,
  },
] as const

export const Sidebar: React.FC<SidebarProps> = ({
  isMobileOpen,
  onCloseMobile,
  onOpenGlobalSearch,
}) => {
  const { user, logout } = useAuth()

  const initials = user
    ? user.avatarInitials ||
      (user.full_name || user.name || '')
        .split(' ')
        .map(p => p[0])
        .join('')
        .slice(0, 2)
        .toUpperCase()
    : null

  return (
    <>
      {isMobileOpen && (
        <div
          className="fixed inset-0 bg-slate-950/40 backdrop-blur-[1px] z-40 lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Primary Navigation"
        className={cn(
          'fixed lg:sticky top-0 left-0 z-50 h-screen w-64 bg-white border-r border-slate-200 flex flex-col justify-between transition-transform duration-200 ease-out shrink-0',
          isMobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        <div className="flex flex-col flex-1 min-h-0">
          {/* Brand Header */}
          <div className="h-16 px-5 border-b border-slate-100 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-cws-navy flex items-center justify-center shrink-0">
                <svg viewBox="0 0 24 24" className="w-5 h-5 text-white fill-current">
                  <circle cx="12" cy="6.2" r="2.6" />
                  <circle cx="17" cy="9.1" r="2.6" />
                  <circle cx="17" cy="14.9" r="2.6" />
                  <circle cx="12" cy="17.8" r="2.6" />
                  <circle cx="7" cy="14.9" r="2.6" />
                  <circle cx="7" cy="9.1" r="2.6" />
                  <circle cx="12" cy="12" r="2" fill="#F2C94C" />
                </svg>
              </div>
              <div className="leading-tight">
                <div className="text-sm font-bold tracking-tight text-slate-900">
                  CWS SMART ARCHIVE
                </div>
                <div className="text-[11px] text-slate-500 font-medium">
                  Intelligent Media Layer
                </div>
              </div>
            </div>

            <button
              onClick={onCloseMobile}
              className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              aria-label="Close navigation menu"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Global Search Action */}
          <div className="px-4 pt-4 pb-2">
            <button
              onClick={() => {
                onCloseMobile()
                onOpenGlobalSearch()
              }}
              className="w-full flex items-center justify-between px-3 py-2 rounded-xl border border-slate-200 bg-slate-50/70 hover:bg-white hover:border-slate-300 text-xs text-slate-500 transition-colors"
            >
              <span className="flex items-center gap-2 truncate">
                <Search className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span className="truncate">Search archive...</span>
              </span>
              <kbd className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-400">
                ⌘K
              </kbd>
            </button>
          </div>

          {/* Strictly Four Primary Navigation Links */}
          <nav className="flex-1 px-3 py-3 space-y-1 overflow-y-auto">
            {PRIMARY_NAV_ITEMS.map(item => {
              const Icon = item.icon
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={onCloseMobile}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors',
                      isActive
                        ? 'bg-slate-900 text-white shadow-xs'
                        : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100/80'
                    )
                  }
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              )
            })}
          </nav>
        </div>

        {/* Account Status Footer */}
        <div className="p-4 border-t border-slate-100 bg-slate-50/50">
          {user ? (
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5 min-w-0">
                {user.profile_image ? (
                  <img
                    src={user.profile_image}
                    alt={user.full_name || user.name}
                    className="w-8 h-8 rounded-full object-cover border border-slate-200 shrink-0"
                  />
                ) : (
                  <div className="w-8 h-8 rounded-full bg-cws-navy text-white text-xs font-semibold flex items-center justify-center shrink-0">
                    {initials}
                  </div>
                )}
                <div className="min-w-0 leading-tight">
                  <div className="text-xs font-semibold text-slate-900 truncate">
                    {user.full_name || user.name}
                  </div>
                  <div className="text-[11px] text-slate-500 capitalize truncate">
                    {user.role}
                  </div>
                </div>
              </div>
              <button
                onClick={logout}
                title="Sign out"
                className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors shrink-0"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <div className="text-xs text-slate-500 leading-relaxed">
              <div className="font-medium text-slate-700">Not signed in</div>
              <div className="text-[11px] text-slate-400">Open Profile to sign in</div>
            </div>
          )}

          <div className="pt-2 border-t border-slate-200/60 mt-3 text-center">
            <Link
              to="/privacy-policy"
              onClick={onCloseMobile}
              className="text-[11px] text-slate-400 hover:text-slate-600 transition-colors"
            >
              Privacy Policy
            </Link>
          </div>
        </div>
      </aside>
    </>
  )
}
