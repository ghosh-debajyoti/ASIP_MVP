import React, { useState } from 'react'
import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Image as ImageIcon,
  CheckSquare,
  BookOpen,
  Activity,
  Settings,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  UserCheck,
  Edit3,
  Eye,
  LogOut,
} from 'lucide-react'
import { cn } from '../../utils/cn'
import { useAuth } from '../../context/AuthContext'
import { UserRole } from '../../types/user'
import { dashboardService } from '../../services/dashboard.service'
import { useQuery } from '@tanstack/react-query'

interface SidebarProps {
  isMobileOpen: boolean
  onCloseMobile: () => void
}

export const Sidebar: React.FC<SidebarProps> = ({ isMobileOpen, onCloseMobile }) => {
  const [collapsed, setCollapsed] = useState(false)
  const { user, setRole, logout } = useAuth()

  // Fetch pending review count to show badge
  const { data: stats } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => dashboardService.getStats(),
    refetchInterval: 5000,
  })

  const navItems = [
    {
      to: '/dashboard',
      label: 'Dashboard',
      icon: <LayoutDashboard className="w-5 h-5 shrink-0" />,
    },
    {
      to: '/media',
      label: 'Media Library',
      icon: <ImageIcon className="w-5 h-5 shrink-0" />,
    },
    {
      to: '/ai-review',
      label: 'AI Tag Review',
      icon: <CheckSquare className="w-5 h-5 shrink-0" />,
      badge: stats?.pending_reviews ? stats.pending_reviews : undefined,
    },
    {
      to: '/facts',
      label: 'Approved Facts',
      icon: <BookOpen className="w-5 h-5 shrink-0" />,
      badge: stats?.facts_awaiting_approval ? `${stats.facts_awaiting_approval} pending` : undefined,
      badgeColor: 'warning',
    },
    {
      to: '/activity',
      label: 'Activity Log',
      icon: <Activity className="w-5 h-5 shrink-0" />,
    },
    {
      to: '/settings',
      label: 'Settings',
      icon: <Settings className="w-5 h-5 shrink-0" />,
    },
  ]

  const roleIcons: Record<UserRole, React.ReactNode> = {
    admin: <ShieldCheck className="w-3.5 h-3.5 text-cws-yellow" />,
    reviewer: <UserCheck className="w-3.5 h-3.5 text-emerald-400" />,
    editor: <Edit3 className="w-3.5 h-3.5 text-blue-300" />,
    viewer: <Eye className="w-3.5 h-3.5 text-slate-300" />,
  }

  const roleLabels: Record<UserRole, string> = {
    admin: 'Administrator',
    reviewer: 'Reviewer',
    editor: 'Editor',
    viewer: 'Viewer (Read-only)',
  }

  return (
    <>
      {/* Mobile Backdrop */}
      {isMobileOpen && (
        <div
          className="fixed inset-0 bg-cws-navy-950/60 backdrop-blur-xs z-40 lg:hidden"
          onClick={onCloseMobile}
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={cn(
          'fixed lg:sticky top-0 left-0 z-40 h-screen bg-cws-navy text-slate-200 flex flex-col border-r border-cws-navy-800 transition-all duration-300 select-none',
          collapsed ? 'w-20' : 'w-64',
          isMobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        {/* Logo / Header */}
        <div className="p-4 border-b border-cws-navy-800 flex items-center justify-between">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="w-10 h-10 rounded-xl bg-cws-green flex items-center justify-center font-bold text-white shadow-subtle shrink-0">
              <svg viewBox="0 0 24 24" className="w-6 h-6 fill-none stroke-current" strokeWidth="2">
                <path d="M4 18L12 6L20 18H4Z" fill="#F2C94C" fillOpacity="0.3" stroke="#F2C94C" />
                <circle cx="12" cy="13" r="3.5" stroke="#FFFFFF" />
              </svg>
            </div>
            {!collapsed && (
              <div className="leading-tight">
                <div className="font-bold text-white text-base tracking-tight flex items-center gap-1.5">
                  <span>Find Anything</span>
                  <span className="text-cws-yellow font-black text-xs px-1.5 py-0.5 rounded bg-cws-yellow/20 border border-cws-yellow/30">
                    CWS
                  </span>
                </div>
                <div className="text-[11px] text-slate-400 font-medium tracking-wide">
                  Centre for Wildlife Studies
                </div>
              </div>
            )}
          </div>

          <button
            onClick={() => setCollapsed(!collapsed)}
            className="hidden lg:flex p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-cws-navy-800 transition-colors"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1.5">
          {navItems.map(item => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onCloseMobile}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all group relative',
                  isActive
                    ? 'bg-cws-green text-white shadow-subtle'
                    : 'text-slate-300 hover:text-white hover:bg-cws-navy-800'
                )
              }
            >
              {item.icon}
              {!collapsed && (
                <div className="flex-1 flex items-center justify-between">
                  <span>{item.label}</span>
                  {item.badge !== undefined && (
                    <span
                      className={cn(
                        'text-xs px-2 py-0.5 rounded-full font-semibold',
                        item.badgeColor === 'warning'
                          ? 'bg-amber-400/20 text-amber-300 border border-amber-400/30'
                          : 'bg-cws-yellow text-cws-navy'
                      )}
                    >
                      {item.badge}
                    </span>
                  )}
                </div>
              )}
            </NavLink>
          ))}
        </nav>

        {/* Role Switcher & User Profile */}
        <div className="p-3 border-t border-cws-navy-800 bg-cws-navy-900/60">
          {!collapsed ? (
            <div className="space-y-3">
              {/* Persona Switcher for MVP Testing */}
              <div className="bg-cws-navy-800/80 rounded-xl p-2.5 border border-cws-navy-700/60">
                <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider mb-1.5 flex items-center justify-between">
                  <span>Active Role</span>
                  <span className="text-cws-yellow">Test Switcher</span>
                </div>
                <div className="grid grid-cols-2 gap-1 text-xs">
                  {(['admin', 'reviewer', 'editor', 'viewer'] as UserRole[]).map(r => (
                    <button
                      key={r}
                      onClick={() => setRole(r)}
                      className={cn(
                        'px-2 py-1 rounded text-left font-medium transition-colors flex items-center gap-1.5 capitalize',
                        user.role === r
                          ? 'bg-cws-green text-white shadow-xs'
                          : 'text-slate-300 hover:bg-cws-navy-700 hover:text-white'
                      )}
                    >
                      {roleIcons[r]}
                      <span>{r}</span>
                    </button>
                  ))}
                </div>
              </div>

              {/* User details */}
              <div className="flex items-center justify-between gap-2 pt-1">
                <div className="flex items-center gap-2.5 overflow-hidden">
                  <div className="w-8 h-8 rounded-full bg-cws-green-600 border border-cws-green-400 text-white flex items-center justify-center font-bold text-xs shrink-0">
                    {user.avatarInitials}
                  </div>
                  <div className="overflow-hidden leading-tight">
                    <div className="text-xs font-semibold text-white truncate">{user.name}</div>
                    <div className="text-[11px] text-slate-400 truncate">{roleLabels[user.role]}</div>
                  </div>
                </div>
                <button
                  onClick={logout}
                  title="Switch to Viewer (logout)"
                  className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-cws-navy-800 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2 py-2">
              <div
                className="w-9 h-9 rounded-full bg-cws-green-600 border border-cws-green-400 text-white flex items-center justify-center font-bold text-xs"
                title={`${user.name} (${user.role})`}
              >
                {user.avatarInitials}
              </div>
            </div>
          )}
        </div>
      </aside>
    </>
  )
}
