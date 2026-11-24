import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  User as UserIcon,
  Mail,
  Building,
  Shield,
  Key,
  HardDrive,
  Cloud,
  CheckCircle2,
  XCircle,
  LogOut,
  RefreshCw,
  ExternalLink,
  Lock,
} from 'lucide-react'
import { useAuth, KNOWN_PERSONAS } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { driveService } from '../services/drive.service'
import { authService } from '../services/auth.service'
import { Card, CardHeader, CardTitle, CardContent, CardDescription, CardFooter } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Alert } from '../components/ui/Alert'

export const Profile: React.FC = () => {
  const { user, permissions, switchUserPersona, logout } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  // Password reset state
  const [showPasswordChange, setShowPasswordChange] = useState(false)
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [isChangingPassword, setIsChangingPassword] = useState(false)

  // Google Drive connection query
  const { data: driveConn, isLoading: driveLoading } = useQuery({
    queryKey: ['driveConnection'],
    queryFn: () => driveService.getConnection(),
  })

  // Box connection query
  const { data: boxConn, isLoading: boxLoading } = useQuery({
    queryKey: ['boxConnection'],
    queryFn: () => driveService.getBoxConnection(),
  })

  // Drive Connect / Disconnect mutations
  const driveDisconnectMutation = useMutation({
    mutationFn: () => driveService.disconnect(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'info',
        title: 'Google Drive Disconnected',
        message: 'Your Google Drive account has been disconnected.',
      })
    },
  })

  const driveConnectMutation = useMutation({
    mutationFn: (email: string) => driveService.connect(email),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['driveConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'success',
        title: 'Google Drive Connected',
        message: `Successfully connected ${data.connected_email}`,
      })
    },
  })

  // Box Connect / Disconnect mutations
  const boxDisconnectMutation = useMutation({
    mutationFn: () => driveService.disconnectBox(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['boxConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'info',
        title: 'Box Disconnected',
        message: 'Your Box account has been disconnected.',
      })
    },
  })

  const boxConnectMutation = useMutation({
    mutationFn: (email: string) => driveService.connectBox(email),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['boxConnection'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      showToast({
        type: 'success',
        title: 'Box Connected',
        message: `Successfully connected ${data.connected_email}`,
      })
    },
  })

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!currentPassword || !newPassword) {
      showToast({
        type: 'error',
        title: 'Validation Error',
        message: 'Please provide both your current and new password.',
      })
      return
    }
    if (newPassword.length < 8) {
      showToast({
        type: 'error',
        title: 'Weak Password',
        message: 'New password must be at least 8 characters long.',
      })
      return
    }
    if (newPassword !== confirmPassword) {
      showToast({
        type: 'error',
        title: 'Password Mismatch',
        message: 'New password and confirmation do not match.',
      })
      return
    }

    setIsChangingPassword(true)
    try {
      await authService.changePassword(currentPassword, newPassword)
      showToast({
        type: 'success',
        title: 'Password Updated',
        message: 'Your password has been changed securely.',
      })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setShowPasswordChange(false)
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: err?.message || 'Could not change password.',
      })
    } finally {
      setIsChangingPassword(false)
    }
  }

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Page Title */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2.5">
          <UserIcon className="w-6 h-6 text-indigo-600" />
          <span>User Profile & Account</span>
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Manage your personal credentials, organizational access, and connected cloud storage accounts.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Left Column: Profile Card */}
        <div className="md:col-span-1 space-y-6">
          <Card className="border border-slate-200 shadow-sm bg-white overflow-hidden">
            <div className="bg-gradient-to-br from-indigo-900 via-slate-900 to-indigo-950 p-6 text-white text-center">
              <div className="w-20 h-20 rounded-full bg-indigo-500/30 border-2 border-indigo-400/50 flex items-center justify-center text-white text-2xl font-bold mx-auto mb-3 shadow-inner">
                {user.avatarInitials || 'DG'}
              </div>
              <h2 className="text-lg font-bold tracking-tight">{user.name}</h2>
              <p className="text-xs text-indigo-200 mt-0.5 truncate">{user.email}</p>
              <div className="mt-3 inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-xs font-semibold">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                <span className="capitalize">{user.role}</span>
              </div>
            </div>

            <CardContent className="p-5 space-y-4 text-xs text-slate-600">
              <div className="flex items-center gap-2.5 text-slate-700">
                <Building className="w-4 h-4 text-slate-400 shrink-0" />
                <div>
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Organisation</div>
                  <div className="font-medium text-slate-800">{user.organisation || 'Centre for Wildlife Studies (CWS)'}</div>
                </div>
              </div>

              <div className="flex items-center gap-2.5 text-slate-700">
                <Mail className="w-4 h-4 text-slate-400 shrink-0" />
                <div>
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Email</div>
                  <div className="font-medium text-slate-800">{user.email}</div>
                </div>
              </div>

              <div className="flex items-center gap-2.5 text-slate-700">
                <Shield className="w-4 h-4 text-slate-400 shrink-0" />
                <div>
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Account Type</div>
                  <div className="font-medium text-slate-800">
                    {user.role === 'admin' ? 'Administrator' : 'Standard User'}
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex flex-col gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowPasswordChange(!showPasswordChange)}
                  className="w-full justify-center text-xs"
                  leftIcon={<Lock className="w-3.5 h-3.5" />}
                >
                  {showPasswordChange ? 'Cancel Password Change' : 'Change Password'}
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    logout()
                    showToast({
                      type: 'info',
                      title: 'Signed Out',
                      message: 'You have been signed out of your session.',
                    })
                  }}
                  className="w-full justify-center text-xs text-rose-600 hover:text-rose-700 hover:bg-rose-50 border-rose-200"
                  leftIcon={<LogOut className="w-3.5 h-3.5" />}
                >
                  Sign Out
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Switch User Persona Helper (for testing roles) */}
          <Card className="border border-slate-200 shadow-sm bg-white">
            <CardHeader className="p-4 pb-2">
              <CardTitle className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Switch Test Persona
              </CardTitle>
            </CardHeader>
            <CardContent className="p-4 pt-1 space-y-1.5">
              {KNOWN_PERSONAS.map(p => (
                <button
                  key={p.id}
                  onClick={() => {
                    switchUserPersona(p)
                    showToast({
                      type: 'info',
                      title: 'Persona Changed',
                      message: `Switched active session to ${p.name} (${p.role.toUpperCase()})`,
                    })
                  }}
                  className={`w-full text-left px-2.5 py-2 rounded-lg text-xs flex items-center justify-between transition-colors ${
                    user.id === p.id
                      ? 'bg-indigo-50 text-indigo-700 font-semibold border border-indigo-200'
                      : 'text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <div className="truncate">
                    <span className="font-medium">{p.name}</span>
                    <span className="block text-[10px] text-slate-400">{p.email}</span>
                  </div>
                  <span className="text-[10px] uppercase font-bold text-slate-400 ml-2 shrink-0">{p.role}</span>
                </button>
              ))}
            </CardContent>
          </Card>
        </div>

        {/* Right Columns: Password Form & Connected Cloud Storage */}
        <div className="md:col-span-2 space-y-6">
          {/* Password Change Dialog */}
          {showPasswordChange && (
            <Card className="border border-indigo-200 shadow-sm bg-white">
              <CardHeader className="p-5 pb-3">
                <CardTitle className="text-base text-slate-900 flex items-center gap-2">
                  <Key className="w-4 h-4 text-indigo-600" />
                  <span>Update Password</span>
                </CardTitle>
                <CardDescription className="text-xs text-slate-500">
                  Enter your current password and choose a new secure password.
                </CardDescription>
              </CardHeader>
              <form onSubmit={handlePasswordChange}>
                <CardContent className="p-5 pt-0 space-y-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Current Password</label>
                    <input
                      type="password"
                      value={currentPassword}
                      onChange={e => setCurrentPassword(e.target.value)}
                      placeholder="••••••••••••"
                      className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">New Password</label>
                    <input
                      type="password"
                      value={newPassword}
                      onChange={e => setNewPassword(e.target.value)}
                      placeholder="At least 8 characters"
                      className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Confirm New Password</label>
                    <input
                      type="password"
                      value={confirmPassword}
                      onChange={e => setConfirmPassword(e.target.value)}
                      placeholder="Repeat new password"
                      className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                </CardContent>
                <CardFooter className="p-5 pt-0 flex justify-end gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowPasswordChange(false)}
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="primary"
                    size="sm"
                    disabled={isChangingPassword}
                  >
                    {isChangingPassword ? 'Updating...' : 'Save Password'}
                  </Button>
                </CardFooter>
              </form>
            </Card>
          )}

          {/* Connected Storage Accounts Section */}
          <div className="space-y-4">
            <div>
              <h3 className="text-base font-bold text-slate-900 tracking-tight">Connected Cloud Storage</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                CWS SMART ARCHIVE operates as an intelligent read-only metadata layer over your connected cloud accounts. Original files are never modified or moved.
              </p>
            </div>

            {/* Google Drive Connection Card */}
            <Card className="border border-slate-200 shadow-sm bg-white overflow-hidden">
              <CardContent className="p-5">
                <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                  <div className="flex items-start gap-3.5">
                    <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-200 flex items-center justify-center text-blue-600 shrink-0">
                      <HardDrive className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <h4 className="text-sm font-bold text-slate-900">Google Drive</h4>
                        {driveConn?.connected ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                            Connected
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-600 border border-slate-200">
                            <XCircle className="w-3 h-3 text-slate-400" />
                            Disconnected
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {driveConn?.connected
                          ? `Account: ${driveConn.connected_email || user.email}`
                          : 'Connect your personal or institutional Google account to index wildlife assets.'}
                      </p>
                      {driveConn?.connected && (
                        <div className="flex items-center gap-4 text-[11px] text-slate-400 mt-2">
                          <span>Connected on: {driveConn.connected_at ? new Date(driveConn.connected_at).toLocaleDateString() : 'Active'}</span>
                          <span>•</span>
                          <span>Last Sync: {driveConn.last_sync ? new Date(driveConn.last_sync).toLocaleDateString() : 'Pending sync'}</span>
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="shrink-0">
                    {driveConn?.connected ? (
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={driveDisconnectMutation.isPending}
                        onClick={() => driveDisconnectMutation.mutate()}
                        className="text-xs text-rose-600 hover:text-rose-700 hover:bg-rose-50 border-rose-200"
                      >
                        {driveDisconnectMutation.isPending ? 'Disconnecting...' : 'Disconnect'}
                      </Button>
                    ) : (
                      <Button
                        variant="primary"
                        size="sm"
                        disabled={driveConnectMutation.isPending}
                        onClick={() => driveConnectMutation.mutate(user.email)}
                        className="text-xs bg-blue-600 hover:bg-blue-700"
                        leftIcon={<HardDrive className="w-3.5 h-3.5" />}
                      >
                        {driveConnectMutation.isPending ? 'Connecting...' : 'Connect Google Drive'}
                      </Button>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Box Connection Card */}
            <Card className="border border-slate-200 shadow-sm bg-white overflow-hidden">
              <CardContent className="p-5">
                <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                  <div className="flex items-start gap-3.5">
                    <div className="w-10 h-10 rounded-xl bg-sky-50 border border-sky-200 flex items-center justify-center text-sky-600 shrink-0">
                      <Cloud className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <h4 className="text-sm font-bold text-slate-900">Box Cloud Storage</h4>
                        {boxConn?.connected ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                            Connected
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-600 border border-slate-200">
                            <XCircle className="w-3 h-3 text-slate-400" />
                            Disconnected
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {boxConn?.connected
                          ? `Account: ${boxConn.connected_email || user.email}`
                          : 'Connect your Box corporate or personal account for intelligent metadata classification.'}
                      </p>
                      {boxConn?.connected && (
                        <div className="flex items-center gap-4 text-[11px] text-slate-400 mt-2">
                          <span>Connected on: {boxConn.connected_at ? new Date(boxConn.connected_at).toLocaleDateString() : 'Active'}</span>
                          <span>•</span>
                          <span>Last Sync: {boxConn.last_sync ? new Date(boxConn.last_sync).toLocaleDateString() : 'Pending sync'}</span>
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="shrink-0">
                    {boxConn?.connected ? (
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={boxDisconnectMutation.isPending}
                        onClick={() => boxDisconnectMutation.mutate()}
                        className="text-xs text-rose-600 hover:text-rose-700 hover:bg-rose-50 border-rose-200"
                      >
                        {boxDisconnectMutation.isPending ? 'Disconnecting...' : 'Disconnect'}
                      </Button>
                    ) : (
                      <Button
                        variant="primary"
                        size="sm"
                        disabled={boxConnectMutation.isPending}
                        onClick={() => boxConnectMutation.mutate(user.email)}
                        className="text-xs bg-sky-600 hover:bg-sky-700"
                        leftIcon={<Cloud className="w-3.5 h-3.5" />}
                      >
                        {boxConnectMutation.isPending ? 'Connecting...' : 'Connect Box'}
                      </Button>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Institutional Compliance Notice */}
          <Alert variant="info" className="text-xs">
            <strong>Centre for Wildlife Studies Data Governance:</strong> All access tokens are securely managed according to organizational security policy. Only authorized personnel may inspect or modify metadata classifications.
          </Alert>
        </div>
      </div>
    </div>
  )
}
