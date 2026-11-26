import React, { useState, useEffect } from 'react'
import {
  EmailAuthProvider,
  reauthenticateWithCredential,
  updatePassword as fbUpdatePassword,
  verifyBeforeUpdateEmail,
} from 'firebase/auth'
import { auth } from '../lib/firebase'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { authService } from '../services/auth.service'
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  CardDescription,
} from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Badge } from '../components/ui/Badge'
import { Alert } from '../components/ui/Alert'
import { Modal } from '../components/ui/Modal'
import { Skeleton } from '../components/ui/Skeleton'
import {
  User as UserIcon,
  Mail,
  Building,
  Briefcase,
  ShieldCheck,
  ShieldAlert,
  Key,
  LogOut,
  ExternalLink,
  Eye,
  EyeOff,
  CheckCircle2,
  AlertTriangle,
  Lock,
  Edit3,
  RefreshCw,
} from 'lucide-react'

export const Profile: React.FC = () => {
  const {
    firebaseUser,
    user,
    isAuthLoading,
    sendPasswordReset,
    resendVerificationEmail,
    logout,
    setAuthenticatedUser,
  } = useAuth()
  const { showToast } = useToast()

  // --- Profile Edit State ---
  const [isEditingProfile, setIsEditingProfile] = useState(false)
  const [fullName, setFullName] = useState('')
  const [title, setTitle] = useState('')
  const [organisation, setOrganisation] = useState('')
  const [profileImage, setProfileImage] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)

  // --- Change Password State (Email/Password users) ---
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showCurrentPassword, setShowCurrentPassword] = useState(false)
  const [showNewPassword, setShowNewPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [passwordError, setPasswordError] = useState<string | null>(null)
  const [passwordSuccess, setPasswordSuccess] = useState<string | null>(null)
  const [updatingPassword, setUpdatingPassword] = useState(false)
  const [sendingReset, setSendingReset] = useState(false)

  // --- Change Email Modal State ---
  const [isEmailModalOpen, setIsEmailModalOpen] = useState(false)
  const [newEmail, setNewEmail] = useState('')
  const [emailCurrentPassword, setEmailCurrentPassword] = useState('')
  const [showEmailCurrentPassword, setShowEmailCurrentPassword] = useState(false)
  const [emailChangeError, setEmailChangeError] = useState<string | null>(null)
  const [emailChangeSuccess, setEmailChangeSuccess] = useState<string | null>(null)
  const [submittingEmailChange, setSubmittingEmailChange] = useState(false)

  // --- All Devices Revoke Modal State ---
  const [isRevokeModalOpen, setIsRevokeModalOpen] = useState(false)
  const [revokingSessions, setRevokingSessions] = useState(false)

  // --- Resend Verification Link State ---
  const [resendingVerification, setResendingVerification] = useState(false)

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || user.name || '')
      setTitle(user.title || '')
      setOrganisation(user.organisation || '')
      setProfileImage(user.profile_image || '')
    }
  }, [user])

  if (isAuthLoading) {
    return (
      <div className="space-y-6 max-w-4xl mx-auto py-2">
        <Skeleton className="h-9 w-48 rounded-xl" />
        <Skeleton className="h-64 rounded-2xl" />
        <Skeleton className="h-72 rounded-2xl" />
        <Skeleton className="h-48 rounded-2xl" />
      </div>
    )
  }

  if (!user) {
    return (
      <div className="max-w-lg mx-auto py-12">
        <Alert variant="warning" title="Account Unavailable">
          Your workspace account profile could not be loaded. Please sign out and sign in again.
        </Alert>
      </div>
    )
  }

  const isGoogleProvider =
    firebaseUser?.providerData?.some(p => p.providerId === 'google.com') || false

  const displayName = user.full_name || user.name || 'User'
  const initials =
    user.avatarInitials ||
    displayName
      .split(' ')
      .map(p => p[0])
      .join('')
      .slice(0, 2)
      .toUpperCase() ||
    'CW'

  const roleLabelMap: Record<string, string> = {
    admin: 'Administrator',
    reviewer: 'Reviewer',
    editor: 'Editor',
    viewer: 'Viewer',
  }
  const formattedRole = roleLabelMap[user.role.toLowerCase()] || user.role.toUpperCase()

  // --- Handlers ---

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!fullName.trim()) {
      showToast({ type: 'error', title: 'Name Required', message: 'Full name cannot be empty.' })
      return
    }

    setSavingProfile(true)
    try {
      const res = await authService.updateProfile({
        full_name: fullName.trim(),
        title: title.trim(),
        organisation: organisation.trim(),
        profile_image: profileImage.trim() || undefined,
      })
      setAuthenticatedUser(res.user, res.permissions)
      setIsEditingProfile(false)
      showToast({
        type: 'success',
        title: 'Profile Updated',
        message: 'Your personal details were saved successfully.',
      })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: err?.message || 'Unable to update profile details.',
      })
    } finally {
      setSavingProfile(false)
    }
  }

  const handleCancelEditProfile = () => {
    if (user) {
      setFullName(user.full_name || user.name || '')
      setTitle(user.title || '')
      setOrganisation(user.organisation || '')
      setProfileImage(user.profile_image || '')
    }
    setIsEditingProfile(false)
  }

  const handleUpdatePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setPasswordError(null)
    setPasswordSuccess(null)

    if (!currentPassword) {
      setPasswordError('Please enter your current password.')
      return
    }
    if (newPassword.length < 6) {
      setPasswordError('New password must be at least 6 characters long.')
      return
    }
    if (newPassword !== confirmPassword) {
      setPasswordError('New password and confirmation password do not match.')
      return
    }
    if (currentPassword === newPassword) {
      setPasswordError('New password must be different from your current password.')
      return
    }

    if (!auth?.currentUser || !firebaseUser?.email) {
      setPasswordError('Authentication session is not available. Please sign in again.')
      return
    }

    setUpdatingPassword(true)
    try {
      const credential = EmailAuthProvider.credential(firebaseUser.email, currentPassword)
      await reauthenticateWithCredential(auth.currentUser, credential)
      await fbUpdatePassword(auth.currentUser, newPassword)

      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setPasswordSuccess('Password updated successfully. Please use your new password next time you sign in.')
      showToast({
        type: 'success',
        title: 'Password Changed',
        message: 'Your account password has been updated.',
      })
    } catch (err: any) {
      const code = err?.code || ''
      let msg = 'Failed to update password. Please check your current password.'
      if (code === 'auth/wrong-password' || code === 'auth/invalid-credential') {
        msg = 'The current password you entered is incorrect.'
      } else if (code === 'auth/weak-password') {
        msg = 'New password is too weak. Please choose at least 6 characters.'
      } else if (code === 'auth/requires-recent-login') {
        msg = 'For security, please sign out and sign in again before changing your password.'
      }
      setPasswordError(msg)
    } finally {
      setUpdatingPassword(false)
    }
  }

  const handleSendPasswordReset = async () => {
    const targetEmail = user?.email || firebaseUser?.email
    if (!targetEmail) return

    setSendingReset(true)
    try {
      await sendPasswordReset(targetEmail)
      showToast({
        type: 'success',
        title: 'Password Reset Email Sent',
        message: `A password reset link was sent to ${targetEmail}. Please check your inbox.`,
      })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Reset Request Failed',
        message: err?.message || 'Unable to request password reset email.',
      })
    } finally {
      setSendingReset(false)
    }
  }

  const handleRequestEmailChange = async (e: React.FormEvent) => {
    e.preventDefault()
    setEmailChangeError(null)
    setEmailChangeSuccess(null)

    const targetEmail = newEmail.trim().toLowerCase()
    if (!targetEmail || !targetEmail.includes('@')) {
      setEmailChangeError('Please enter a valid email address.')
      return
    }
    if (targetEmail === user.email.toLowerCase()) {
      setEmailChangeError('New email address must be different from your current email.')
      return
    }

    if (!auth?.currentUser) {
      setEmailChangeError('Authentication session not found. Please sign in again.')
      return
    }

    setSubmittingEmailChange(true)
    try {
      // If Email/Password user, reauthenticate with current password first
      if (!isGoogleProvider) {
        if (!emailCurrentPassword) {
          setEmailChangeError('Please enter your current password to authorize this email change.')
          setSubmittingEmailChange(false)
          return
        }
        const credential = EmailAuthProvider.credential(auth.currentUser.email || user.email, emailCurrentPassword)
        await reauthenticateWithCredential(auth.currentUser, credential)
      }

      // Send verification email to new email address
      await verifyBeforeUpdateEmail(auth.currentUser, targetEmail)

      setEmailChangeSuccess(
        `A verification link has been sent to ${targetEmail}. Please check your inbox and click the verification link to complete the email change.`
      )
      setEmailCurrentPassword('')
      showToast({
        type: 'success',
        title: 'Verification Link Sent',
        message: `Verification email sent to ${targetEmail}.`,
      })
    } catch (err: any) {
      const code = err?.code || ''
      let msg = err?.message || 'Could not initiate email change.'
      if (code === 'auth/wrong-password' || code === 'auth/invalid-credential') {
        msg = 'Incorrect current password provided.'
      } else if (code === 'auth/email-already-in-use') {
        msg = 'This email address is already in use by another account.'
      } else if (code === 'auth/requires-recent-login') {
        msg = 'Please sign out and sign back in before updating your email address.'
      }
      setEmailChangeError(msg)
    } finally {
      setSubmittingEmailChange(false)
    }
  }

  const handleRevokeAllSessions = async () => {
    setRevokingSessions(true)
    try {
      await authService.revokeAllSessions()
      showToast({
        type: 'success',
        title: 'All Sessions Revoked',
        message: 'Signed out of all devices. Please sign in again.',
      })
      setIsRevokeModalOpen(false)
      await logout()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Revocation Failed',
        message: err?.message || 'Could not revoke sessions.',
      })
      setRevokingSessions(false)
    }
  }

  const handleResendVerification = async () => {
    setResendingVerification(true)
    try {
      await resendVerificationEmail()
      showToast({
        type: 'success',
        title: 'Verification Email Sent',
        message: 'Please check your inbox to verify your email address.',
      })
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Resend Failed',
        message: err?.message || 'Unable to resend verification email.',
      })
    } finally {
      setResendingVerification(false)
    }
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">My Account</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Manage your personal profile, authentication credentials, and account settings.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => logout()}
            leftIcon={<LogOut className="w-3.5 h-3.5" />}
          >
            Sign Out
          </Button>
        </div>
      </div>

      {/* ==================================================================== */}
      {/* SECTION 1: PERSONAL INFORMATION */}
      {/* ==================================================================== */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4">
          <div className="space-y-1">
            <CardTitle className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <UserIcon className="w-4 h-4 text-cws-navy" />
              <span>Personal Information</span>
            </CardTitle>
            <CardDescription>
              Your personal profile details visible to workspace collaborators.
            </CardDescription>
          </div>
          {!isEditingProfile && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsEditingProfile(true)}
              leftIcon={<Edit3 className="w-3.5 h-3.5" />}
            >
              Edit Profile
            </Button>
          )}
        </CardHeader>

        <CardContent>
          {!isEditingProfile ? (
            /* View Mode */
            <div className="space-y-6">
              {/* Profile Header Avatar & Key Highlights */}
              <div className="flex flex-col sm:flex-row sm:items-center gap-4 p-4 rounded-xl bg-slate-50/70 border border-slate-200/60">
                {user.profile_image ? (
                  <img
                    src={user.profile_image}
                    alt={displayName}
                    className="w-16 h-16 rounded-2xl object-cover border border-slate-200 shadow-sm shrink-0"
                    onError={e => {
                      ;(e.target as HTMLElement).style.display = 'none'
                    }}
                  />
                ) : (
                  <div className="w-16 h-16 rounded-2xl bg-cws-navy text-white font-bold text-xl flex items-center justify-center shadow-sm shrink-0">
                    {initials}
                  </div>
                )}
                <div className="space-y-1.5 flex-1 min-w-0">
                  <div className="flex items-center gap-2.5 flex-wrap">
                    <h2 className="text-lg font-bold text-slate-900 truncate">{displayName}</h2>
                    <Badge variant="info" size="sm">
                      {formattedRole}
                    </Badge>
                    <Badge
                      variant={user.email_verified ? 'success' : 'warning'}
                      size="sm"
                      icon={user.email_verified ? <CheckCircle2 className="w-3 h-3" /> : <AlertTriangle className="w-3 h-3" />}
                    >
                      {user.email_verified ? 'Verified Email' : 'Unverified Email'}
                    </Badge>
                  </div>
                  <div className="text-xs text-slate-600 flex items-center gap-1.5 truncate">
                    <Mail className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                    <span className="truncate">{user.email}</span>
                  </div>
                </div>
              </div>

              {/* Information Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-4 text-xs pt-1">
                <div className="space-y-1">
                  <span className="text-slate-400 font-medium">Full Name</span>
                  <p className="font-semibold text-slate-800 text-sm">{user.full_name || user.name || '—'}</p>
                </div>

                <div className="space-y-1">
                  <span className="text-slate-400 font-medium">Email Address</span>
                  <div className="flex items-center gap-2">
                    <p className="font-semibold text-slate-800 text-sm">{user.email}</p>
                    <span className="text-[11px] text-slate-400 font-normal">(Managed via Auth)</span>
                  </div>
                </div>

                <div className="space-y-1">
                  <span className="text-slate-400 font-medium">Designation / Job Title</span>
                  <div className="flex items-center gap-1.5 text-slate-800 font-medium text-sm">
                    <Briefcase className="w-3.5 h-3.5 text-slate-400" />
                    <span>{user.title || 'Not specified'}</span>
                  </div>
                </div>

                <div className="space-y-1">
                  <span className="text-slate-400 font-medium">Organisation</span>
                  <div className="flex items-center gap-1.5 text-slate-800 font-medium text-sm">
                    <Building className="w-3.5 h-3.5 text-slate-400" />
                    <span>{user.organisation || 'Centre for Wildlife Studies (CWS)'}</span>
                  </div>
                </div>

                <div className="space-y-1 sm:col-span-2 pt-2 border-t border-slate-100">
                  <span className="text-slate-400 font-medium">Application Role</span>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-800 text-sm">{formattedRole}</span>
                    <span className="text-[11px] text-slate-400 bg-slate-100 px-2 py-0.5 rounded-md">
                      Read-only • Managed by workspace administrator
                    </span>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            /* Edit Mode */
            <form onSubmit={handleSaveProfile} className="space-y-4 max-w-xl">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Full Name <span className="text-rose-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={e => setFullName(e.target.value)}
                  placeholder="Enter your full name"
                  className="w-full px-3.5 py-2 text-xs rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy focus:ring-1 focus:ring-cws-navy"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                    Designation / Title
                  </label>
                  <input
                    type="text"
                    value={title}
                    onChange={e => setTitle(e.target.value)}
                    placeholder="e.g. Wildlife Biologist"
                    className="w-full px-3.5 py-2 text-xs rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy focus:ring-1 focus:ring-cws-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                    Organisation
                  </label>
                  <input
                    type="text"
                    value={organisation}
                    onChange={e => setOrganisation(e.target.value)}
                    placeholder="e.g. Centre for Wildlife Studies"
                    className="w-full px-3.5 py-2 text-xs rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy focus:ring-1 focus:ring-cws-navy"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Profile Picture URL (Optional)
                </label>
                <input
                  type="url"
                  value={profileImage}
                  onChange={e => setProfileImage(e.target.value)}
                  placeholder="https://example.com/avatar.jpg"
                  className="w-full px-3.5 py-2 text-xs rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy focus:ring-1 focus:ring-cws-navy"
                />
              </div>

              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/70 text-xs text-slate-500 space-y-1">
                <p>
                  <strong>Note:</strong> Your email address and application role ({formattedRole}) cannot be modified here.
                  To update your email, use the <em>Email Address Management</em> section below.
                </p>
              </div>

              <div className="flex items-center gap-2.5 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleCancelEditProfile}
                  disabled={savingProfile}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="primary"
                  size="sm"
                  isLoading={savingProfile}
                >
                  Save Profile Changes
                </Button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>

      {/* ==================================================================== */}
      {/* SECTION 2: ACCOUNT SECURITY */}
      {/* ==================================================================== */}
      <Card>
        <CardHeader className="space-y-1 pb-4">
          <CardTitle className="text-base font-semibold text-slate-900 flex items-center gap-2">
            <Key className="w-4 h-4 text-cws-navy" />
            <span>Account Security</span>
          </CardTitle>
          <CardDescription>
            Manage your password, login security credentials, and active device sessions.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-6">
          {/* Sub-section A: Password & Authentication Provider */}
          {isGoogleProvider ? (
            /* Google Sign-In Card */
            <div className="p-4 rounded-xl bg-slate-50/80 border border-slate-200/70 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <div className="w-9 h-9 rounded-xl bg-white border border-slate-200 flex items-center justify-center shrink-0 shadow-xs">
                  <svg className="w-5 h-5" viewBox="0 0 24 24">
                    <path
                      fill="#4285F4"
                      d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                    />
                    <path
                      fill="#34A853"
                      d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                    />
                    <path
                      fill="#FBBC05"
                      d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
                    />
                    <path
                      fill="#EA4335"
                      d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
                    />
                  </svg>
                </div>
                <div className="space-y-0.5">
                  <h4 className="text-sm font-semibold text-slate-800">
                    Google Sign-In Account
                  </h4>
                  <p className="text-xs text-slate-500 leading-relaxed max-w-md">
                    Your password is managed securely by Google. Changes to your password, multi-factor authentication, or recovery options must be made in your Google Account.
                  </p>
                </div>
              </div>
              <a
                href="https://myaccount.google.com/security"
                target="_blank"
                rel="noopener noreferrer"
                className="shrink-0"
              >
                <Button
                  variant="outline"
                  size="sm"
                  rightIcon={<ExternalLink className="w-3.5 h-3.5" />}
                >
                  Manage Google Account
                </Button>
              </a>
            </div>
          ) : (
            /* Email & Password Management Form */
            <div className="space-y-4 p-4 rounded-xl bg-slate-50/60 border border-slate-200/70">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h4 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                    <Lock className="w-4 h-4 text-slate-500" />
                    <span>Change Password</span>
                  </h4>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Update the password used to sign in with your email address.
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleSendPasswordReset}
                  isLoading={sendingReset}
                  className="text-xs text-cws-navy hover:underline"
                >
                  Forgot Password?
                </Button>
              </div>

              {passwordError && (
                <Alert variant="error" title="Password Error">
                  {passwordError}
                </Alert>
              )}

              {passwordSuccess && (
                <Alert variant="success" title="Success">
                  {passwordSuccess}
                </Alert>
              )}

              <form onSubmit={handleUpdatePassword} className="space-y-3.5 max-w-md text-xs">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">
                    Current Password
                  </label>
                  <div className="relative">
                    <input
                      type={showCurrentPassword ? 'text' : 'password'}
                      required
                      value={currentPassword}
                      onChange={e => setCurrentPassword(e.target.value)}
                      placeholder="Enter current password"
                      className="w-full pl-3 pr-9 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                    />
                    <button
                      type="button"
                      onClick={() => setShowCurrentPassword(!showCurrentPassword)}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    >
                      {showCurrentPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block font-medium text-slate-700 mb-1">
                      New Password
                    </label>
                    <div className="relative">
                      <input
                        type={showNewPassword ? 'text' : 'password'}
                        required
                        minLength={6}
                        value={newPassword}
                        onChange={e => setNewPassword(e.target.value)}
                        placeholder="Min 6 characters"
                        className="w-full pl-3 pr-9 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                      />
                      <button
                        type="button"
                        onClick={() => setShowNewPassword(!showNewPassword)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                      >
                        {showNewPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                  </div>

                  <div>
                    <label className="block font-medium text-slate-700 mb-1">
                      Confirm New Password
                    </label>
                    <div className="relative">
                      <input
                        type={showConfirmPassword ? 'text' : 'password'}
                        required
                        minLength={6}
                        value={confirmPassword}
                        onChange={e => setConfirmPassword(e.target.value)}
                        placeholder="Re-enter new password"
                        className="w-full pl-3 pr-9 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                      />
                      <button
                        type="button"
                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                      >
                        {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between pt-1">
                  <span className="text-[11px] text-slate-400">
                    Must be at least 6 characters long.
                  </span>
                  <Button
                    type="submit"
                    variant="primary"
                    size="sm"
                    isLoading={updatingPassword}
                  >
                    Update Password
                  </Button>
                </div>
              </form>
            </div>
          )}

          {/* Sub-section B: Email Address Management */}
          <div className="pt-4 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-0.5">
              <h4 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                <Mail className="w-4 h-4 text-slate-500" />
                <span>Email Address Management</span>
              </h4>
              <p className="text-xs text-slate-500">
                Primary sign-in email: <strong className="text-slate-700">{user.email}</strong>
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setNewEmail('')
                setEmailCurrentPassword('')
                setEmailChangeError(null)
                setEmailChangeSuccess(null)
                setIsEmailModalOpen(true)
              }}
            >
              Update Email Address
            </Button>
          </div>

          {/* Sub-section C: Session Management */}
          <div className="pt-4 border-t border-slate-100 space-y-3">
            <div>
              <h4 className="text-sm font-semibold text-slate-800">
                Session Management
              </h4>
              <p className="text-xs text-slate-500 mt-0.5">
                Control active login sessions and device access.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={() => logout()}
                leftIcon={<LogOut className="w-3.5 h-3.5" />}
              >
                Sign Out from This Device
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIsRevokeModalOpen(true)}
                leftIcon={<ShieldAlert className="w-3.5 h-3.5 text-rose-500" />}
                className="text-rose-600 hover:bg-rose-50 border-rose-200"
              >
                Sign Out from All Devices
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* ==================================================================== */}
      {/* SECTION 3: ACCOUNT STATUS */}
      {/* ==================================================================== */}
      <Card>
        <CardHeader className="space-y-1 pb-4">
          <CardTitle className="text-base font-semibold text-slate-900 flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-cws-navy" />
            <span>Account Status</span>
          </CardTitle>
          <CardDescription>
            Overview of your current workspace account standing and verification.
          </CardDescription>
        </CardHeader>

        <CardContent>
          <div className="divide-y divide-slate-100 text-xs">
            {/* Row 1: Account Standing */}
            <div className="py-3 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-emerald-50 border border-emerald-100 text-emerald-600 flex items-center justify-center shrink-0">
                  <CheckCircle2 className="w-4 h-4" />
                </div>
                <div>
                  <p className="font-semibold text-slate-800">Account Standing</p>
                  <p className="text-slate-500 text-[11px]">
                    {user.is_active
                      ? 'Account is active in good standing with full workspace access.'
                      : 'Account is currently inactive. Contact your administrator.'}
                  </p>
                </div>
              </div>
              <Badge variant={user.is_active ? 'success' : 'neutral'} size="sm">
                {user.is_active ? 'Active' : 'Inactive'}
              </Badge>
            </div>

            {/* Row 2: Email Verification */}
            <div className="py-3 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div
                  className={`w-8 h-8 rounded-lg border flex items-center justify-center shrink-0 ${
                    user.email_verified
                      ? 'bg-emerald-50 border-emerald-100 text-emerald-600'
                      : 'bg-amber-50 border-amber-100 text-amber-600'
                  }`}
                >
                  <Mail className="w-4 h-4" />
                </div>
                <div>
                  <p className="font-semibold text-slate-800">Email Verification</p>
                  <p className="text-slate-500 text-[11px]">
                    {user.email_verified
                      ? 'Email address is verified for secure sign-in and recovery.'
                      : 'Your email address is unverified. Verification is recommended.'}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {!user.email_verified && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleResendVerification}
                    isLoading={resendingVerification}
                    leftIcon={<RefreshCw className="w-3 h-3" />}
                    className="text-xs"
                  >
                    Resend Verification
                  </Button>
                )}
                <Badge variant={user.email_verified ? 'success' : 'warning'} size="sm">
                  {user.email_verified ? 'Verified' : 'Unverified'}
                </Badge>
              </div>
            </div>

            {/* Row 3: Primary Sign-in Provider */}
            <div className="py-3 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-cws-navy-50 border border-cws-navy-100 text-cws-navy flex items-center justify-center shrink-0">
                  <Key className="w-4 h-4" />
                </div>
                <div>
                  <p className="font-semibold text-slate-800">Sign-In Method</p>
                  <p className="text-slate-500 text-[11px]">
                    {isGoogleProvider
                      ? 'Authenticated via Google OAuth 2.0.'
                      : 'Authenticated via email and secure password.'}
                  </p>
                </div>
              </div>
              <Badge variant="info" size="sm">
                {isGoogleProvider ? 'Google Sign-In' : 'Email & Password'}
              </Badge>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* ==================================================================== */}
      {/* MODAL: UPDATE EMAIL ADDRESS */}
      {/* ==================================================================== */}
      <Modal
        isOpen={isEmailModalOpen}
        onClose={() => setIsEmailModalOpen(false)}
        title="Update Email Address"
        description="Request a secure email change through Firebase Authentication."
      >
        <form onSubmit={handleRequestEmailChange} className="space-y-4 text-xs pt-1">
          {emailChangeError && (
            <Alert variant="error" title="Error">
              {emailChangeError}
            </Alert>
          )}

          {emailChangeSuccess && (
            <Alert variant="success" title="Verification Link Sent">
              {emailChangeSuccess}
            </Alert>
          )}

          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Current Email Address
            </label>
            <input
              type="email"
              disabled
              value={user.email}
              className="w-full px-3 py-2 rounded-xl bg-slate-100 border border-slate-200 text-slate-500 cursor-not-allowed"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              New Email Address <span className="text-rose-500">*</span>
            </label>
            <input
              type="email"
              required
              value={newEmail}
              onChange={e => setNewEmail(e.target.value)}
              placeholder="e.g. new.email@cwsindia.org"
              className="w-full px-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
            />
          </div>

          {!isGoogleProvider && (
            <div>
              <label className="block font-semibold text-slate-700 mb-1">
                Current Password <span className="text-rose-500">*</span>
              </label>
              <div className="relative">
                <input
                  type={showEmailCurrentPassword ? 'text' : 'password'}
                  required
                  value={emailCurrentPassword}
                  onChange={e => setEmailCurrentPassword(e.target.value)}
                  placeholder="Enter current password to authorize"
                  className="w-full pl-3 pr-9 py-2 rounded-xl border border-slate-200 focus:outline-none focus:border-cws-navy"
                />
                <button
                  type="button"
                  onClick={() => setShowEmailCurrentPassword(!showEmailCurrentPassword)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {showEmailCurrentPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>
          )}

          <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/80 text-[11px] text-slate-500 leading-relaxed">
            <p>
              A verification email will be dispatched to your new address. Once verified in your inbox, sign in using your new email to finalize updating your workspace account.
            </p>
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2 border-t border-slate-100">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setIsEmailModalOpen(false)}
              disabled={submittingEmailChange}
            >
              Close
            </Button>
            <Button
              type="submit"
              variant="primary"
              size="sm"
              isLoading={submittingEmailChange}
            >
              Send Verification Email
            </Button>
          </div>
        </form>
      </Modal>

      {/* ==================================================================== */}
      {/* MODAL: SIGN OUT ALL DEVICES CONFIRMATION */}
      {/* ==================================================================== */}
      <Modal
        isOpen={isRevokeModalOpen}
        onClose={() => !revokingSessions && setIsRevokeModalOpen(false)}
        title="Sign Out of All Devices?"
        description="Revoke all active device sessions across browsers and devices."
      >
        <div className="space-y-4 text-xs pt-1">
          <div className="p-3.5 rounded-xl bg-rose-50/80 border border-rose-200 text-rose-800 flex items-start gap-3">
            <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <div className="space-y-1 leading-relaxed">
              <p className="font-semibold text-rose-900">Are you sure you want to sign out everywhere?</p>
              <p className="text-[11px] text-rose-700">
                This operation will invalidate all refresh tokens and active sessions across all computers, tablets, and phones. You will be signed out immediately and must log in again with your credentials.
              </p>
            </div>
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2 border-t border-slate-100">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setIsRevokeModalOpen(false)}
              disabled={revokingSessions}
            >
              Cancel
            </Button>
            <Button
              type="button"
              variant="danger"
              size="sm"
              isLoading={revokingSessions}
              onClick={handleRevokeAllSessions}
              leftIcon={<LogOut className="w-3.5 h-3.5" />}
            >
              Sign Out Everywhere
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
