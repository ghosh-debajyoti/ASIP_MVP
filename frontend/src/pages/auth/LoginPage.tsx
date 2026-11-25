import React, { useState, useEffect } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { Eye, EyeOff, LogIn } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { isFirebaseConfigured, firebaseConfigError } from '../../lib/firebase'
import { AuthCardLayout } from '../../components/auth/AuthCardLayout'
import { FirebaseSyncStatusView } from '../../components/auth/FirebaseSyncStatusView'
import { Button } from '../../components/ui/Button'
import { Alert } from '../../components/ui/Alert'

export const LoginPage: React.FC = () => {
  const {
    firebaseUser,
    isAuthenticated,
    isEmailVerified,
    isAuthLoading,
    syncError,
    loginWithEmail,
    loginWithGoogle,
    refreshVerificationAndSync,
    logout,
  } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const redirectTarget = (location.state as { from?: { pathname?: string } })?.from?.pathname || '/dashboard'

  useEffect(() => {
    if (isAuthLoading) return
    if (isAuthenticated) {
      navigate(redirectTarget, { replace: true })
    } else if (firebaseUser && !isEmailVerified) {
      navigate('/verify-email', { replace: true })
    }
  }, [firebaseUser, isAuthenticated, isEmailVerified, isAuthLoading, navigate, redirectTarget])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMsg(null)

    if (!email.trim() || !email.includes('@')) {
      setErrorMsg('Please enter a valid email address.')
      return
    }
    if (!password) {
      setErrorMsg('Please enter your password.')
      return
    }

    setSubmitting(true)
    try {
      await loginWithEmail(email, password)
    } catch (err: any) {
      setErrorMsg(err?.message || 'Unable to sign in.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleGoogleLogin = async () => {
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

  // When signed into Firebase + email verified, either show syncing progress or backend sync error clearly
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
      title="Sign in to CWS SMART ARCHIVE"
      subtitle="Access the intelligent wildlife media repository"
    >
      {!isFirebaseConfigured && (
        <Alert variant="error" title="Firebase Not Configured">
          {firebaseConfigError}
        </Alert>
      )}

      {errorMsg && (
        <Alert variant="error" title="Sign In Failed">
          {errorMsg}
        </Alert>
      )}

      <form onSubmit={handleSubmit} className="space-y-4 text-xs">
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
          <div className="flex items-center justify-between mb-1">
            <label className="block font-medium text-slate-700">Password</label>
            <Link
              to="/forgot-password"
              className="text-cws-navy font-medium hover:underline"
            >
              Forgot password?
            </Link>
          </div>
          <div className="relative">
            <input
              type={showPassword ? 'text' : 'password'}
              autoComplete="current-password"
              required
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="Enter password"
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

        <Button
          type="submit"
          variant="primary"
          size="md"
          isLoading={submitting || isAuthLoading}
          disabled={!isFirebaseConfigured}
          leftIcon={<LogIn className="w-4 h-4" />}
          className="w-full"
        >
          Sign In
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
        disabled={!isFirebaseConfigured || submitting || isAuthLoading}
        onClick={handleGoogleLogin}
        className="w-full flex items-center justify-center gap-2"
      >
        <svg className="w-4 h-4" viewBox="0 0 24 24" aria-hidden="true">
          <path
            fill="#4285F4"
            d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17Z"
          />
          <path
            fill="#34A853"
            d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24Z"
          />
          <path
            fill="#FBBC05"
            d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14Z"
          />
          <path
            fill="#EA4335"
            d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96Z"
          />
        </svg>
        <span>Continue with Google</span>
      </Button>

      <p className="text-center text-xs text-slate-500 pt-1">
        Don't have an account?{' '}
        <Link to="/register" className="text-cws-navy font-semibold hover:underline">
          Create account
        </Link>
      </p>
    </AuthCardLayout>
  )
}
