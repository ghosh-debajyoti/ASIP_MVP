import React from 'react'
import { User as FirebaseUser } from 'firebase/auth'
import { LogOut, RefreshCw } from 'lucide-react'
import { Button } from '../ui/Button'
import { Alert } from '../ui/Alert'

interface FirebaseSyncStatusViewProps {
  firebaseUser: FirebaseUser
  syncError: string | null
  isLoading?: boolean
  errorTitle?: string
  onRetrySync: () => void
  onLogout: () => void
}

export const FirebaseSyncStatusView: React.FC<FirebaseSyncStatusViewProps> = ({
  firebaseUser,
  syncError,
  isLoading = false,
  errorTitle = 'Workspace Account Sync Failed',
  onRetrySync,
  onLogout,
}) => {
  if (isLoading) {
    return (
      <div className="py-6 text-center space-y-3">
        <div className="w-7 h-7 rounded-full border-2 border-slate-300 border-t-slate-900 animate-spin mx-auto" />
        <p className="text-xs text-slate-500">Connecting to backend workspace...</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <Alert variant="error" title={errorTitle}>
        {syncError || 'Could not verify your workspace account with the backend server.'}
      </Alert>
      <div className="text-xs text-slate-600 bg-slate-50 border border-slate-200 rounded-xl p-3 space-y-1">
        <div>
          <strong>Signed-in Email:</strong> {firebaseUser.email}
        </div>
        <div>
          <strong>Firebase UID:</strong>{' '}
          <code className="font-mono text-[11px] bg-white px-1 py-0.5 rounded border border-slate-200 select-all">
            {firebaseUser.uid}
          </code>
        </div>
      </div>
      <div className="flex items-center justify-end gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={onLogout}
          leftIcon={<LogOut className="w-3.5 h-3.5" />}
        >
          Sign Out
        </Button>
        <Button
          type="button"
          variant="primary"
          size="sm"
          onClick={onRetrySync}
          leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
        >
          Retry Sync
        </Button>
      </div>
    </div>
  )
}
