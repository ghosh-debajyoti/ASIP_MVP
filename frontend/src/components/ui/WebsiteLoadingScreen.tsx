import React from 'react'
import { BrandLogo } from './BrandLogo'

interface WebsiteLoadingScreenProps {
  status?: string
  detail?: string
  overlay?: boolean
}

export const WebsiteLoadingScreen: React.FC<WebsiteLoadingScreenProps> = ({
  status = 'Loading CWS SMART ARCHIVE...',
  detail = 'Preparing approved media & institutional archive workspace',
  overlay = false,
}) => {
  return (
    <div
      className={
        overlay
          ? 'fixed inset-0 z-50 bg-[#F7F9F8] flex flex-col items-center justify-center p-6 text-center select-none'
          : 'min-h-screen bg-[#F7F9F8] flex flex-col items-center justify-center p-6 text-center select-none'
      }
    >
      <div className="relative flex flex-col items-center max-w-sm w-full space-y-5">
        <div className="relative flex items-center justify-center w-52 h-52 sm:w-56 sm:h-56">
          <div className="cws-logo-halo" aria-hidden="true" />
          <BrandLogo
            variant="full"
            priority="high"
            className="relative z-10 w-44 h-44 sm:w-48 sm:h-48 object-contain cws-logo-float drop-shadow-xs"
          />
        </div>

        <div className="w-56 sm:w-64 space-y-2.5 flex flex-col items-center">
          <progress
            aria-label={status}
            className="cws-splash-progress w-full"
          />

          <div
            role="status"
            aria-live="polite"
            className="flex flex-col items-center gap-1"
          >
            <div className="inline-flex items-center gap-2 text-xs sm:text-sm font-semibold text-cws-navy">
              <span
                className="w-2 h-2 rounded-full bg-cws-green cws-status-dot"
                aria-hidden="true"
              />
              <span>{status}</span>
            </div>
            {detail && (
              <p className="text-[11px] text-slate-500 font-medium">
                {detail}
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
