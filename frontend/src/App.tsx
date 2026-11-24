import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import { AppLayout } from './components/layout/AppLayout'

// Pages
import { Dashboard } from './pages/Dashboard'
import { MediaLibrary } from './pages/MediaLibrary'
import { MediaDetails } from './pages/MediaDetails'
import { Activity } from './pages/Activity'
import { Settings } from './pages/Settings'
import { Profile } from './pages/Profile'
import { NotFound } from './pages/NotFound'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60, // 1 minute
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              <Route element={<AppLayout />}>
                {/* 5 Core Top-Level Routes */}
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/media" element={<MediaLibrary />} />
                <Route path="/media/:id" element={<MediaDetails />} />
                <Route path="/activity" element={<Activity />} />
                <Route path="/settings" element={<Settings />} />
                <Route path="/profile" element={<Profile />} />

                {/* Legacy redirects mapped to appropriate main sections */}
                <Route path="/drive" element={<Navigate to="/settings" replace />} />
                <Route path="/ai-review" element={<Navigate to="/media" replace />} />
                <Route path="/facts" element={<Navigate to="/dashboard" replace />} />

                {/* 404 Catch-All */}
                <Route path="*" element={<NotFound />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  )
}

export default App
