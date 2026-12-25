import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { BrandLogo } from '../src/components/ui/BrandLogo'
import { WebsiteLoadingScreen } from '../src/components/ui/WebsiteLoadingScreen'

test('BrandLogo renders new full and emblem logo images with proper fetchpriority', () => {
  const fullHtml = renderToStaticMarkup(
    React.createElement(BrandLogo, { variant: 'full', priority: 'high' })
  )
  assert.equal(fullHtml.includes('src="/logo-full.png"'), true)
  assert.equal(fullHtml.includes('fetchpriority="high"'), true)

  const markHtml = renderToStaticMarkup(React.createElement(BrandLogo, { variant: 'mark' }))
  assert.equal(markHtml.includes('src="/logo-mark.png"'), true)
  assert.equal(markHtml.includes('fetchpriority='), false)
})

test('WebsiteLoadingScreen renders centered logo animation, indeterminate progress bar, and live status', () => {
  const html = renderToStaticMarkup(
    React.createElement(WebsiteLoadingScreen, {
      status: 'Verifying authentication session...',
      detail: 'Checking account permissions and secure archive access',
      overlay: true,
    })
  )

  assert.equal(html.includes('src="/logo-full.png"'), true)
  assert.equal(html.includes('cws-logo-float'), true)
  assert.equal(html.includes('cws-logo-halo'), true)
  assert.equal(html.includes('<progress'), true)
  assert.equal(html.includes('class="cws-splash-progress w-full"'), true)
  assert.equal(html.includes('role="status"'), true)
  assert.equal(html.includes('aria-live="polite"'), true)
  assert.equal(html.includes('Verifying authentication session...'), true)
  assert.equal(html.includes('Checking account permissions and secure archive access'), true)
})

test('All website logo slots and HTML splash use the new assets without legacy 6-dot paw SVGs', () => {
  const publicDir = path.resolve(process.cwd(), 'public')
  for (const file of ['logo-full.png', 'logo-mark.png', 'favicon.png', 'apple-touch-icon.png']) {
    assert.equal(fs.existsSync(path.join(publicDir, file)), true, `Missing asset ${file}`)
  }

  const indexHtml = fs.readFileSync(path.resolve(process.cwd(), 'index.html'), 'utf-8')
  assert.equal(indexHtml.includes('href="/favicon.png"'), true)
  assert.equal(indexHtml.includes('src="/logo-full.png"'), true)
  assert.equal(indexHtml.includes('Loading CWS SMART ARCHIVE...'), true)

  for (const relPath of [
    'src/components/layout/Sidebar.tsx',
    'src/components/layout/AppLayout.tsx',
    'src/components/auth/AuthCardLayout.tsx',
    'src/pages/PrivacyPolicy.tsx',
  ]) {
    const content = fs.readFileSync(path.resolve(process.cwd(), relPath), 'utf-8')
    assert.equal(content.includes('BrandLogo'), true, `${relPath} missing BrandLogo`)
    assert.equal(content.includes('cx="12" cy="6.2"'), false, `${relPath} still has legacy SVG icon`)
  }
})
