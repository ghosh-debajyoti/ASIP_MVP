import React, { useState, useEffect } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { MailCheck, RefreshCw, Send, LogOut } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { AuthCardLayout } from '../../components/auth/AuthCardLayout'
import { Button } from '../../components/ui/Button'
import { Alert } from '../../components/ui/Alert'

export const VerifyEmailPage: React.FC = () => {
  const {
    firebaseUser,
    isAuthenticated,
    isEmailVerified,
    isAuthLoading,
    syncError,
    resendVerificationEmail,
    refreshVerificationAndSync,
    logout,
  } = useAuth()
  const navigate = useNavigate()

  const [resending, setResending] = useState(false)
  const [checking, setChecking] = useState(false)
  const [feedback, setFeedback] = useState<{ type: 'success' | 'info' | 'error'; text: string } | null>(null)

  useEffect(() => {
    if (!isAuthLoading && isAuthenticated && isEmailVerified) {
      navigate('/dashboard', { replace: true })
    }
  }, [isAuthLoading, isAuthenticated, isEmailVerified, navigate])

  if (!isAuthLoading && !firebaseUser) {
    return <Navigate to="/login" replace />
  }

  const handleResend = async () => {
    setFeedback(null)
    setResending(true)
    try {
      await resendVerificationEmail()
      setFeedback({
        type: 'success',
        text: `Verification email sent to ${firebaseUser?.email}. Check your inbox and spam folder.`,
      })
    } catch (err: any) {
      setFeedback({
        type: 'error',
        text: err?.message || 'Unable to resend verification email.',
      })
    } finally {
      setResending(false)
    }
  }

  const handleCheckStatus = async () => {
    setFeedback(null)
    setChecking(true)
    try {
      const verified = await refreshVerificationAndSync()
      if (verified) {
        navigate('/dashboard', { replace: true })
      } else {
        setFeedback({
          type: 'info',
          text: 'Your email is not verified yet. Open the verification link in your inbox and click refresh again.',
        })
      }
    } finally {
      setChecking(false)
    }
  }

  return (
    <AuthCardLayout
      title="Verify your email address"
      subtitle="Email verification is required before accessing CWS SMART ARCHIVE"
    >
      <div className="flex flex-col items-center text-center space-y-2 py-1">
        <div className="w-12 h-12 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-center text-amber-700">
          <MailCheck className="w-6 h-6" />
        </div>
        <p className="text-xs text-slate-600 leading-relaxed">
          We sent a verification link to{' '}
          <strong className="text-slate-900">{firebaseUser?.email}</strong>. Click the link in that
          email, then refresh below to enter the archive.
        </p>
      </div>

      {feedback && (
        <Alert
          variant={
            feedback.type === 'success'
              ? 'success'
              : feedback.type === 'error'
              ? 'error'
              : 'info'
          }
        >
          {feedback.text}
        </Alert>
      )}

      {syncError && (
        <Alert variant="error" title="Workspace Synchronization Notice">
          {syncError}
        </Alert>
      )}

      <div className="space-y-2.5">
        <Button
          type="button"
          variant="primary"
          size="md"
          isLoading={checking}
          onClick={handleCheckStatus}
          leftIcon={<RefreshCw className="w-4 h-4" />}
          className="w-full"
        >
          I've Verified My Email — Continue
        </Button>

        <Button
          type="button"
          variant="outline"
          size="md"
          isLoading={resending}
          onClick={handleResend}
          leftIcon={<Send className="w-4 h-4" />}
          className="w-full"
        >
          Resend Verification Email
        </Button>
      </div>

      <div className="pt-3 border-t border-slate-100 text-center">
        <button
          type="button"
          onClick={() => logout()}
          className="inline-flex items-center gap-1.5 text-xs text-slate-500 hover:text-rose-600 font-medium"
        >
          <LogOut className="w-3.5 h-3.5" />
          <span>Sign out and use a different account</span>
        </button>
      </div>
    </AuthCardLayout>
  )
}
