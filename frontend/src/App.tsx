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
import { AIReview } from './pages/AIReview'
import { FactsRegister } from './pages/FactsRegister'
import { FactDetails } from './pages/FactDetails'
import { FactForm } from './pages/FactForm'
import { Activity } from './pages/Activity'
import { Settings } from './pages/Settings'
import { DrivePage } from './pages/DrivePage'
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
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/media" element={<MediaLibrary />} />
                <Route path="/media/:id" element={<MediaDetails />} />
                <Route path="/ai-review" element={<AIReview />} />
                <Route path="/facts" element={<FactsRegister />} />
                <Route path="/facts/new" element={<FactForm />} />
                <Route path="/facts/:id" element={<FactDetails />} />
                <Route path="/facts/:id/edit" element={<FactForm />} />
                <Route path="/activity" element={<Activity />} />
                <Route path="/drive" element={<DrivePage />} />
                <Route path="/settings" element={<Settings />} />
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
