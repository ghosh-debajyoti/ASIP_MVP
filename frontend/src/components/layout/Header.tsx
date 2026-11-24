import React from 'react'
import { Search, Menu, Cloud, RefreshCw } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { driveService } from '../../services/drive.service'
import { useMutation, useQueryClient } from '@tanstack/react-query'

interface HeaderProps {
  onOpenMobileSidebar: () => void
  onOpenGlobalSearch: () => void
}

export const Header: React.FC<HeaderProps> = ({
  onOpenMobileSidebar,
  onOpenGlobalSearch,
}) => {
  const { user, permissions } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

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

  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur-md border-b border-cws-border px-4 sm:px-6 py-3 flex items-center justify-between gap-4">
      {/* Left: Mobile Menu & Search trigger */}
      <div className="flex items-center gap-3 flex-1 max-w-xl">
        <button
          onClick={onOpenMobileSidebar}
          className="p-2 -ml-2 rounded-lg text-slate-600 hover:bg-slate-100 lg:hidden transition-colors"
          aria-label="Open mobile menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        {/* Global Search Bar */}
        <button
          onClick={onOpenGlobalSearch}
          className="flex-1 flex items-center justify-between gap-2 px-3.5 py-2 rounded-xl border border-cws-border bg-cws-bg text-sm text-slate-400 hover:border-cws-navy-300 hover:bg-white transition-all text-left shadow-subtle group"
        >
          <div className="flex items-center gap-2.5 truncate">
            <Search className="w-4 h-4 text-slate-400 group-hover:text-cws-navy transition-colors shrink-0" />
            <span className="truncate">
              Search wildlife media, species, or approved facts...
            </span>
          </div>
          <kbd className="hidden sm:inline-flex items-center px-1.5 py-0.5 text-[10px] font-semibold text-slate-500 bg-white border border-slate-200 rounded shadow-xs">
            Ctrl + K
          </kbd>
        </button>
      </div>

      {/* Right: Drive Sync & Status */}
      <div className="flex items-center gap-3">
        {/* Drive Sync Action */}
        {permissions.canSyncDrive && (
          <button
            onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
            className="hidden sm:inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border border-cws-border bg-white text-xs font-medium text-cws-text-primary hover:bg-slate-50 hover:border-cws-navy-300 transition-colors shadow-subtle disabled:opacity-50"
            title="Scan Google Drive for modified metadata or new files"
          >
            <RefreshCw
              className={`w-3.5 h-3.5 text-cws-green ${syncMutation.isPending ? 'animate-spin' : ''}`}
            />
            <span>{syncMutation.isPending ? 'Syncing Drive...' : 'Sync Drive'}</span>
          </button>
        )}

        {/* Drive Connected Status Badge */}
        <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-[11px] font-medium text-emerald-800">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <Cloud className="w-3.5 h-3.5 text-emerald-700" />
          <span>Drive Connected</span>
        </div>

        {/* Role Tag */}
        <div className="px-2.5 py-1 rounded-full bg-cws-navy-50 border border-cws-navy-200 text-xs font-semibold text-cws-navy capitalize">
          {user.role}
        </div>
      </div>
    </header>
  )
}
