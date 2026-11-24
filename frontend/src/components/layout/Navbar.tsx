import React, { useState } from 'react'
import { NavLink, Link } from 'react-router-dom'
import { Menu, X, LayoutDashboard, Image, Clock, Settings as SettingsIcon, User } from 'lucide-react'
import { cn } from '../../utils/cn'

export const Navbar: React.FC = () => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const navLinks = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/media', label: 'Media', icon: Image },
    { to: '/activity', label: 'History / Activity', icon: Clock },
    { to: '/settings', label: 'Settings', icon: SettingsIcon },
    { to: '/profile', label: 'Profile', icon: User },
  ]

  return (
    <header className="sticky top-0 z-40 bg-white border-b border-slate-200/80 shadow-[0_2px_10px_-3px_rgba(16,43,70,0.05)] select-none">
      <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        {/* Left: Brand Identity & Floral Emblem */}
        <Link
          to="/dashboard"
          className="flex items-center gap-2.5 shrink-0 group py-1"
        >
          {/* Stylized 6-petal rosette emblem for CWS */}
          <div className="w-8 h-8 flex items-center justify-center shrink-0 transition-transform group-hover:scale-105 duration-200">
            <svg viewBox="0 0 24 24" className="w-full h-full text-slate-900 fill-current">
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
            <span className="font-extrabold text-slate-900 text-base sm:text-lg tracking-tight whitespace-nowrap">
              CWS SMART ARCHIVE
            </span>
          </div>
        </Link>

        {/* Center/Right: Exactly the five required navigation items */}
        <nav className="hidden md:flex items-center gap-1 lg:gap-2 h-full">
          {navLinks.map(link => {
            const Icon = link.icon
            return (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  cn(
                    'h-16 flex items-center gap-2 text-sm font-medium transition-colors relative whitespace-nowrap px-3.5',
                    isActive
                      ? 'text-indigo-600 font-semibold'
                      : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50/80 rounded-lg h-10 my-auto'
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon className={cn('w-4 h-4', isActive ? 'text-indigo-600' : 'text-slate-400')} />
                    <span>{link.label}</span>
                    {isActive && (
                      <span className="absolute bottom-0 left-2 right-2 h-[2.5px] bg-indigo-600 rounded-t-full" />
                    )}
                  </>
                )}
              </NavLink>
            )
          })}
        </nav>

        {/* Mobile Hamburger Menu Toggle */}
        <div className="flex md:hidden items-center">
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100 focus:outline-none"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Mobile Drawer Navigation (exact 5 items) */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-slate-200 bg-white px-4 py-3 space-y-1 shadow-lg">
          {navLinks.map(link => {
            const Icon = link.icon
            return (
              <NavLink
                key={link.to}
                to={link.to}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-indigo-50 text-indigo-700 font-semibold'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                  )
                }
              >
                <Icon className="w-4 h-4 text-slate-500" />
                <span>{link.label}</span>
              </NavLink>
            )
          })}
        </div>
      )}
    </header>
  )
}
