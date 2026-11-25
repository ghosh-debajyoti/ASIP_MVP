import React, { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, UserPlus } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { isFirebaseConfigured, firebaseConfigError } from '../../lib/firebase'
import { AuthCardLayout } from '../../components/auth/AuthCardLayout'
import { FirebaseSyncStatusView } from '../../components/auth/FirebaseSyncStatusView'
import { Button } from '../../components/ui/Button'
import { Alert } from '../../components/ui/Alert'

export const RegisterPage: React.FC = () => {
  const {
    firebaseUser,
    isAuthenticated,
    isEmailVerified,
    isAuthLoading,
    syncError,
    registerWithEmail,
    loginWithGoogle,
    refreshVerificationAndSync,
    logout,
  } = useAuth()
  const navigate = useNavigate()

  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (isAuthLoading) return
    if (isAuthenticated) {
      navigate('/dashboard', { replace: true })
    } else if (firebaseUser && !isEmailVerified) {
      navigate('/verify-email', { replace: true })
    }
  }, [firebaseUser, isAuthenticated, isEmailVerified, isAuthLoading, navigate])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMsg(null)

    if (!fullName.trim() || fullName.trim().length < 2) {
      setErrorMsg('Please enter your full name.')
      return
    }
    if (!email.trim() || !email.includes('@')) {
      setErrorMsg('Please enter a valid email address.')
      return
    }
    if (password.length < 6) {
      setErrorMsg('Password must be at least 6 characters long.')
      return
    }
    if (password !== confirmPassword) {
      setErrorMsg('Password confirmation does not match.')
      return
    }

    setSubmitting(true)
    try {
      await registerWithEmail(fullName, email, password)
      navigate('/verify-email', { replace: true })
    } catch (err: any) {
      setErrorMsg(err?.message || 'Registration failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleGoogleSignUp = async () => {
    setErrorMsg(null)
    setSubmitting(true)
    try {
      await loginWithGoogle()
    } catch (err: any) {
      setErrorMsg(err?.message || 'Google Sign-In failed.')
    } finally {
      setSubmitting(false)
    }
  }

  // Never show registration form when already signed into a verified Firebase session
  if (firebaseUser && isEmailVerified && !isAuthenticated) {
    return (
      <AuthCardLayout
        title="Completing Sign In"
        subtitle="Synchronizing your verified Firebase session with CWS SMART ARCHIVE"
      >
        <FirebaseSyncStatusView
          firebaseUser={firebaseUser}
          syncError={syncError}
          isLoading={isAuthLoading}
          errorTitle="Backend Synchronization Failed"
          onRetrySync={() => refreshVerificationAndSync()}
          onLogout={() => logout()}
        />
      </AuthCardLayout>
    )
  }

  return (
    <AuthCardLayout
      title="Create your archive account"
      subtitle="Register with CWS SMART ARCHIVE via Firebase Authentication"
    >
      {!isFirebaseConfigured && (
        <Alert variant="error" title="Firebase Not Configured">
          {firebaseConfigError}
        </Alert>
      )}

      {(errorMsg || syncError) && (
        <Alert variant="error" title="Registration / Sync Failed">
          {errorMsg || syncError}
        </Alert>
      )}

      <form onSubmit={handleSubmit} className="space-y-4 text-xs">
        <div>
          <label className="block font-medium text-slate-700 mb-1">Full name</label>
          <input
            type="text"
            autoComplete="name"
            required
            value={fullName}
            onChange={e => setFullName(e.target.value)}
            placeholder="e.g. Ananya Rao"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
          />
        </div>

        <div>
          <label className="block font-medium text-slate-700 mb-1">Email address</label>
          <input
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={e => setEmail(e.target.value)}
            placeholder="name@organisation.org"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
          />
        </div>

        <div>
          <label className="block font-medium text-slate-700 mb-1">Password</label>
          <div className="relative">
            <input
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              required
              minLength={6}
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="At least 6 characters"
              className="w-full pl-3 pr-10 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
            />
            <button
              type="button"
              onClick={() => setShowPassword(v => !v)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>

        <div>
          <label className="block font-medium text-slate-700 mb-1">Confirm password</label>
          <input
            type={showPassword ? 'text' : 'password'}
            autoComplete="new-password"
            required
            value={confirmPassword}
            onChange={e => setConfirmPassword(e.target.value)}
            placeholder="Repeat password"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-cws-navy/20 focus:border-cws-navy"
          />
        </div>

        <Button
          type="submit"
          variant="primary"
          size="md"
          isLoading={submitting}
          disabled={!isFirebaseConfigured}
          leftIcon={<UserPlus className="w-4 h-4" />}
          className="w-full"
        >
          Create Account
        </Button>
      </form>

      <div className="relative flex items-center py-1">
        <div className="flex-grow border-t border-slate-200" />
        <span className="shrink mx-3 text-[11px] uppercase tracking-wider text-slate-400 font-medium">
          Or
        </span>
        <div className="flex-grow border-t border-slate-200" />
      </div>

      <Button
        type="button"
        variant="outline"
        size="md"
        disabled={!isFirebaseConfigured || submitting}
        onClick={handleGoogleSignUp}
        className="w-full"
      >
        Continue with Google
      </Button>

      <p className="text-center text-xs text-slate-500 pt-1">
        Already have an account?{' '}
        <Link to="/login" className="text-cws-navy font-semibold hover:underline">
          Sign in
        </Link>
      </p>
    </AuthCardLayout>
  )
}
