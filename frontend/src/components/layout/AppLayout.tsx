import React from 'react'
import { Outlet } from 'react-router-dom'
import { Navbar } from './Navbar'
import { ToastContainer } from './ToastContainer'

export const AppLayout: React.FC = () => {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col font-sans">
      {/* Top Navbar with exactly 5 items: Dashboard, Media, History / Activity, Settings, Profile */}
      <Navbar />

      {/* Main Content Area */}
      <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
        <Outlet />
      </main>

      {/* Floating Notification Toasts */}
      <ToastContainer />
    </div>
  )
}
