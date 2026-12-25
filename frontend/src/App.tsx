import React, { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import { AppLayout } from './components/layout/AppLayout'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { WebsiteLoadingScreen } from './components/ui/WebsiteLoadingScreen'

// Auth Pages
import { LoginPage } from './pages/auth/LoginPage'
import { RegisterPage } from './pages/auth/RegisterPage'
import { ForgotPasswordPage } from './pages/auth/ForgotPasswordPage'
import { VerifyEmailPage } from './pages/auth/VerifyEmailPage'
import { PrivacyPolicy } from './pages/PrivacyPolicy'

// Four Primary Pages (+ Media Detail view & NotFound)
import { Dashboard } from './pages/Dashboard'
import { MediaLibrary } from './pages/MediaLibrary'
import { MediaDetails } from './pages/MediaDetails'
import { FactLookup } from './pages/FactLookup'
import { Settings } from './pages/Settings'
import { Profile } from './pages/Profile'
import { NotFound } from './pages/NotFound'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 30,
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})

const InitialAppSplashGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthLoading, firebaseUser } = useAuth()
  const [minBootDone, setMinBootDone] = useState(false)

  useEffect(() => {
    const timer = window.setTimeout(() => setMinBootDone(true), 700)
    return () => window.clearTimeout(timer)
  }, [])

  if (!minBootDone || isAuthLoading) {
    const status = isAuthLoading
      ? firebaseUser
        ? 'Connecting to CWS SMART ARCHIVE workspace...'
        : 'Verifying authentication session...'
      : 'Preparing CWS SMART ARCHIVE interface...'

    const detail = isAuthLoading
      ? 'Validating Firebase session & archive permissions'
      : 'Loading media library & verified fact lookup tools'

    return <WebsiteLoadingScreen status={status} detail={detail} overlay />
  }

  return <>{children}</>
}

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ToastProvider>
          <InitialAppSplashGate>
            <BrowserRouter>
              <Routes>
                {/* Public Authentication & Policy Routes */}
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                <Route path="/verify-email" element={<VerifyEmailPage />} />
                <Route path="/privacy-policy" element={<PrivacyPolicy />} />

                {/* Protected Application Routes */}
                <Route element={<ProtectedRoute />}>
                  <Route element={<AppLayout />}>
                    <Route path="/" element={<Navigate to="/dashboard" replace />} />
                    <Route path="/dashboard" element={<Dashboard />} />
                    <Route path="/media" element={<MediaLibrary />} />
                    <Route path="/media/:id" element={<MediaDetails />} />
                    <Route path="/facts" element={<FactLookup />} />
                    <Route path="/settings" element={<Settings />} />
                    <Route path="/profile" element={<Profile />} />
                    <Route path="*" element={<NotFound />} />
                  </Route>
                </Route>
              </Routes>
            </BrowserRouter>
          </InitialAppSplashGate>
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  )
}

export default App
