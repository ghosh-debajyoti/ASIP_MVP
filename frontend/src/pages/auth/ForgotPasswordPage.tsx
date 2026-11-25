import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { Mail, ArrowLeft } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { isFirebaseConfigured, firebaseConfigError } from '../../lib/firebase'
import { AuthCardLayout } from '../../components/auth/AuthCardLayout'
import { Button } from '../../components/ui/Button'
import { Alert } from '../../components/ui/Alert'

export const ForgotPasswordPage: React.FC = () => {
  const { sendPasswordReset } = useAuth()
  const [email, setEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [sent, setSent] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMsg(null)
    if (!email.trim() || !email.includes('@')) {
      setErrorMsg('Please enter a valid email address.')
      return
    }

    setSubmitting(true)
    try {
      await sendPasswordReset(email)
      setSent(true)
    } catch (err: any) {
      setErrorMsg(err?.message || 'Unable to send password reset email.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthCardLayout
      title="Reset your password"
      subtitle="We will send a Firebase password reset link to your email"
    >
      {!isFirebaseConfigured && (
        <Alert variant="error" title="Firebase Not Configured">
          {firebaseConfigError}
        </Alert>
      )}

      {errorMsg && (
        <Alert variant="error" title="Request Failed">
          {errorMsg}
        </Alert>
      )}

      {sent ? (
        <div className="space-y-4">
          <Alert variant="success" title="Reset Email Sent">
            If an account exists for <strong>{email}</strong>, a password reset link has been sent.
            Check your inbox and follow the instructions to choose a new password.
          </Alert>
          <Link
            to="/login"
            className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Return to Sign In</span>
          </Link>
        </div>
      ) : (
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

          <Button
            type="submit"
            variant="primary"
            size="md"
            isLoading={submitting}
            disabled={!isFirebaseConfigured}
            leftIcon={<Mail className="w-4 h-4" />}
            className="w-full"
          >
            Send Password Reset Link
          </Button>

          <div className="text-center pt-1">
            <Link
              to="/login"
              className="inline-flex items-center gap-1 text-slate-600 hover:text-slate-900 font-medium"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Sign In</span>
            </Link>
          </div>
        </form>
      )}
    </AuthCardLayout>
  )
}
