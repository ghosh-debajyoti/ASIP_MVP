import React from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { FirebaseSyncStatusView } from './FirebaseSyncStatusView'

export const ProtectedRoute: React.FC = () => {
  const {
    firebaseUser,
    user,
    isEmailVerified,
    isAuthLoading,
    syncError,
    refreshVerificationAndSync,
    logout,
  } = useAuth()
  const location = useLocation()

  if (isAuthLoading) {
    return (
      <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center p-6">
        <div className="text-center space-y-3">
          <div className="w-8 h-8 rounded-full border-2 border-slate-300 border-t-slate-900 animate-spin mx-auto" />
          <p className="text-xs font-medium text-slate-500">
            Verifying authentication session...
          </p>
        </div>
      </div>
    )
  }

  if (!firebaseUser) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  if (!isEmailVerified) {
    return <Navigate to="/verify-email" replace />
  }

  if (syncError || !user) {
    return (
      <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center p-4">
        <div className="w-full max-w-md bg-white rounded-2xl border border-slate-200 p-6 shadow-subtle">
          <FirebaseSyncStatusView
            firebaseUser={firebaseUser}
            syncError={syncError}
            isLoading={false}
            errorTitle="Workspace Account Sync Failed"
            onRetrySync={() => refreshVerificationAndSync()}
            onLogout={() => logout()}
          />
        </div>
      </div>
    )
  }

  return <Outlet />
}
