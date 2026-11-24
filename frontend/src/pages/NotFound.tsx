import React from 'react'
import { Link } from 'react-router-dom'
import { Button } from '../components/ui/Button'
import { Compass } from 'lucide-react'

export const NotFound: React.FC = () => {
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center text-center p-6 space-y-4">
      <div className="w-16 h-16 rounded-2xl bg-cws-navy-50 text-cws-navy flex items-center justify-center">
        <Compass className="w-8 h-8 text-cws-green" />
      </div>
      <h1 className="text-2xl font-bold text-cws-navy">Page Not Found</h1>
      <p className="text-sm text-cws-text-secondary max-w-sm">
        The requested URL was not found in CWS SMART ARCHIVE.
      </p>
      <Link to="/dashboard">
        <Button variant="primary">Return to Dashboard</Button>
      </Link>
    </div>
  )
}
