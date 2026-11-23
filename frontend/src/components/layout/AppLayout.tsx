import React, { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Navbar } from './Navbar'
import { DemoBanner } from './DemoBanner'
import { ToastContainer } from './ToastContainer'
import { GlobalSearchModal } from './GlobalSearchModal'

export const AppLayout: React.FC = () => {
  const [isGlobalSearchOpen, setIsGlobalSearchOpen] = useState(false)

  return (
    <div className="min-h-screen bg-cws-bg flex flex-col font-sans">
      {/* Top Banner for Demonstration Data */}
      <DemoBanner />

      {/* WellBridge-Inspired Top Navbar */}
      <Navbar onOpenGlobalSearch={() => setIsGlobalSearchOpen(true)} />

      {/* Main Content Area */}
      <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
        <Outlet />
      </main>

      {/* Global Search Dialog */}
      <GlobalSearchModal
        isOpen={isGlobalSearchOpen}
        onClose={() => setIsGlobalSearchOpen(false)}
      />

      {/* Floating Notification Toasts */}
      <ToastContainer />
    </div>
  )
}
