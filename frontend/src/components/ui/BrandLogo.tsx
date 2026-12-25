import React from 'react'

interface BrandLogoProps {
  variant?: 'mark' | 'full'
  priority?: 'high' | 'default'
  alt?: string
  className?: string
  width?: number
  height?: number
}

export const BrandLogo: React.FC<BrandLogoProps> = ({
  variant = 'mark',
  priority = 'default',
  alt,
  className = 'w-10 h-10 object-contain',
  width = 512,
  height = 512,
}) => {
  const src = variant === 'full' ? '/logo-full.png' : '/logo-mark.png'
  const resolvedAlt =
    alt ||
    (variant === 'full'
      ? 'CWS SMART ARCHIVE — Centre for Wildlife Studies logo'
      : 'CWS SMART ARCHIVE emblem')

  return (
    <img
      src={src}
      alt={resolvedAlt}
      width={width}
      height={height}
      decoding={priority === 'high' ? 'sync' : 'async'}
      {...(priority === 'high'
        ? ({ fetchpriority: 'high' } as React.ImgHTMLAttributes<HTMLImageElement>)
        : {})}
      className={className}
    />
  )
}
