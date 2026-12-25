import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import {
  getExternalUseDisplayMeta,
  getRightsDisplayMeta,
  normalizeRightsStatus,
} from '../src/utils/rights'
import { getOriginalDriveSource } from '../src/utils/driveSource'
import { isValidSourceHttpUrl, resolveFactSourceLink } from '../src/utils/factualAnswer'
import { MediaCard } from '../src/components/media/MediaCard'
import { MediaRightsBadges, OriginalDriveLink } from '../src/components/media/MediaRightsAndSource'
import { MediaItem } from '../src/types/media'

function makeSampleMedia(overrides: Partial<MediaItem> = {}): MediaItem {
  return {
    id: 'med-sample-01',
    drive_file_id: '1ValidSampleDriveId99',
    source_provider: 'google_drive',
    parent_folder_id: '1SampleParent88',
    file_name: 'TIGER_CAMERA_TRAP.jpg',
    drive_url: 'https://drive.google.com/file/d/1ValidSampleDriveId99/view?usp=drivesdk',
    original_url: 'https://drive.google.com/file/d/1ValidSampleDriveId99/view?usp=drivesdk',
    source_available: true,
    thumbnail_url: 'https://example.com/thumb.jpg',
    preview_url: null,
    mime_type: 'image/jpeg',
    media_type: 'image',
    description: 'Camera trap sample frame',
    species_common: 'Bengal Tiger',
    species_scientific: 'Panthera tigris',
    location: 'Nagarahole',
    capture_date: '2025-11-10',
    keywords: [],
    ai_suggested_tags: [],
    verified_tags: [],
    review_status: 'verified',
    ai_analysis_status: 'completed',
    ai_categories: [],
    usage_rights_status: 'unknown',
    rights_verified: false,
    external_use_eligible: false,
    external_use_status: 'blocked',
    created_at: '2025-11-11T00:00:00Z',
    updated_at: '2025-11-11T00:00:00Z',
    ...overrides,
  }
}

test('Phase 2 rights normalization never silently promotes missing, invalid, or unverified records to cleared', () => {
  assert.equal(normalizeRightsStatus(undefined), 'unknown')
  assert.equal(normalizeRightsStatus(null), 'unknown')
  assert.equal(normalizeRightsStatus(''), 'unknown')
  assert.equal(normalizeRightsStatus('known'), 'pending_verification')
  assert.equal(normalizeRightsStatus('pending_verification'), 'pending_verification')
  assert.equal(normalizeRightsStatus('unclear'), 'unclear')
  assert.equal(normalizeRightsStatus('restricted'), 'restricted')
  assert.equal(normalizeRightsStatus('cleared'), 'cleared')
  assert.equal(normalizeRightsStatus('cleared', false), 'pending_verification')
  assert.equal(normalizeRightsStatus('unexpected_value'), 'unknown')
})

test('Task 2 rights display metadata maps all five states plus missing fallback accurately', () => {
  assert.equal(getRightsDisplayMeta('cleared').label, 'Rights cleared')
  assert.equal(getRightsDisplayMeta('cleared').badgeVariant, 'success')

  assert.equal(getRightsDisplayMeta('restricted').label, 'Restricted – external use prohibited')
  assert.equal(getRightsDisplayMeta('restricted').badgeVariant, 'danger')

  assert.equal(getRightsDisplayMeta('unclear').label, 'Rights unclear – verification required')
  assert.equal(getRightsDisplayMeta('unclear').badgeVariant, 'warning')

  assert.equal(getRightsDisplayMeta('unknown').label, 'Usage rights not recorded')
  assert.equal(getRightsDisplayMeta('unknown').badgeVariant, 'warning')

  assert.equal(getRightsDisplayMeta(null).label, 'Usage rights not recorded')
  assert.equal(getRightsDisplayMeta('invalid_state').label, 'Usage rights not recorded')

  assert.equal(getRightsDisplayMeta('pending_verification').label, 'Pending human verification')
  assert.equal(getRightsDisplayMeta('pending_verification').badgeVariant, 'info')
})

test('Task 2 external-use status remains strictly separate from rights clearance', () => {
  const clearedUnapproved = getExternalUseDisplayMeta('cleared', 'not_approved', true, 'verified')
  assert.equal(clearedUnapproved.status, 'not_approved')
  assert.equal(clearedUnapproved.label, 'External-use approval required')
  assert.equal(clearedUnapproved.showSeparateBadge, true)

  const clearedApproved = getExternalUseDisplayMeta('cleared', 'approved', true, 'verified')
  assert.equal(clearedApproved.status, 'approved')
  assert.equal(clearedApproved.label, 'External use approved')
  assert.equal(clearedApproved.showSeparateBadge, true)

  // Stale external approval without cleared verified rights or verified review never surfaces as approved
  const clearedUnverifiedReview = getExternalUseDisplayMeta('cleared', 'approved', true, 'pending')
  assert.notEqual(clearedUnverifiedReview.status, 'approved')
  assert.equal(clearedUnverifiedReview.label, 'External-use approval required')

  for (const blockedStatus of ['restricted', 'unclear', 'unknown', 'pending_verification', null]) {
    const blockedMeta = getExternalUseDisplayMeta(blockedStatus, 'approved', false, 'verified')
    assert.equal(blockedMeta.status, 'blocked')
    assert.equal(blockedMeta.label, 'External use blocked')
    assert.equal(blockedMeta.showSeparateBadge, false)
  }
})

test('Phase 1 & Task 2 original Drive source resolver validates URLs and never exposes broken or placeholder links', () => {
  const withWebView = getOriginalDriveSource({
    drive_file_id: '1AbCdEfGhIj',
    drive_url: 'https://drive.google.com/file/d/1AbCdEfGhIj/view?usp=drivesdk',
    source_provider: 'google_drive',
  })
  assert.equal(withWebView.available, true)
  assert.equal(withWebView.linkType, 'webview_link')
  assert.equal(withWebView.url, 'https://drive.google.com/file/d/1AbCdEfGhIj/view?usp=drivesdk')

  const fallbackFromId = getOriginalDriveSource({
    drive_file_id: '1ValidDriveId99',
    drive_url: '',
    source_provider: 'google_drive',
  })
  assert.equal(fallbackFromId.available, true)
  assert.equal(fallbackFromId.linkType, 'drive_file_id')
  assert.equal(fallbackFromId.url, 'https://drive.google.com/file/d/1ValidDriveId99/view')

  const missingBoth = getOriginalDriveSource({
    drive_file_id: '',
    drive_url: '',
    source_provider: '',
    source_available: false,
  })
  assert.equal(missingBoth.available, false)
  assert.equal(missingBoth.url, null)
  assert.equal(missingBoth.linkType, 'unavailable')

  const brokenUrl = getOriginalDriveSource({
    drive_file_id: 'local_only_01',
    drive_url: 'not-a-valid-url',
    source_provider: 'local',
  })
  assert.equal(brokenUrl.available, false)
  assert.equal(brokenUrl.url, null)

  const placeholderDriveUrl = getOriginalDriveSource({
    drive_file_id: 'missing',
    drive_url: 'https://drive.google.com/file/d/missing/view',
    source_provider: 'google_drive',
  })
  assert.equal(placeholderDriveUrl.available, false)
  assert.equal(placeholderDriveUrl.url, null)

  assert.equal(isValidSourceHttpUrl('https://drive.google.com/file/d/missing/view'), false)
  assert.equal(
    resolveFactSourceLink({ original_url: 'https://drive.google.com/file/d/invalid/view' }).available,
    false
  )
})

test('Rendered image cards show exact source links, rights statuses, and separate external-use approval in both grid and list views', () => {
  const cases: Array<{
    item: MediaItem
    expectedTexts: string[]
    forbiddenTexts?: string[]
    expectedHref?: string | null
  }> = [
    {
      item: makeSampleMedia({
        usage_rights_status: 'cleared',
        rights_verified: true,
        external_use_status: 'approved',
        review_status: 'verified',
      }),
      expectedTexts: [
        'Rights cleared',
        'External use approved',
        'Open Original in Google Drive',
      ],
      expectedHref: 'https://drive.google.com/file/d/1ValidSampleDriveId99/view?usp=drivesdk',
    },
    {
      item: makeSampleMedia({
        usage_rights_status: 'cleared',
        rights_verified: true,
        external_use_status: 'not_approved',
        review_status: 'verified',
      }),
      expectedTexts: [
        'Rights cleared',
        'External-use approval required',
        'Open Original in Google Drive',
      ],
      forbiddenTexts: ['External use approved'],
      expectedHref: 'https://drive.google.com/file/d/1ValidSampleDriveId99/view?usp=drivesdk',
    },
    {
      item: makeSampleMedia({
        usage_rights_status: 'restricted',
        external_use_status: 'blocked',
      }),
      expectedTexts: ['Restricted – external use prohibited', 'Open Original in Google Drive'],
      forbiddenTexts: ['Rights cleared', 'External use approved'],
    },
    {
      item: makeSampleMedia({
        usage_rights_status: 'unclear',
        external_use_status: 'blocked',
      }),
      expectedTexts: ['Rights unclear – verification required'],
      forbiddenTexts: ['Rights cleared', 'External use approved'],
    },
    {
      item: makeSampleMedia({
        usage_rights_status: 'unknown',
        external_use_status: 'blocked',
        drive_file_id: '',
        drive_url: '',
        original_url: null,
        source_available: false,
      }),
      expectedTexts: ['Usage rights not recorded', 'Original source unavailable'],
      forbiddenTexts: ['Rights cleared', 'External use approved', 'Open Original in Google Drive'],
      expectedHref: null,
    },
    {
      item: makeSampleMedia({
        usage_rights_status: 'pending_verification',
        external_use_status: 'blocked',
        drive_url: 'not-a-valid-url',
        original_url: null,
      }),
      expectedTexts: ['Pending human verification', 'Original source unavailable'],
      forbiddenTexts: ['Rights cleared', 'External use approved', 'Open Original in Google Drive'],
      expectedHref: null,
    },
  ]

  for (const mode of ['grid', 'list'] as const) {
    for (const tc of cases) {
      const html = renderToStaticMarkup(
        React.createElement(
          MemoryRouter,
          null,
          React.createElement(MediaCard, { item: tc.item, viewMode: mode })
        )
      )
      for (const expected of tc.expectedTexts) {
        assert.equal(html.includes(expected), true, `${mode} mode missing "${expected}"`)
      }
      for (const forbidden of tc.forbiddenTexts || []) {
        assert.equal(html.includes(forbidden), false, `${mode} mode unexpectedly contained "${forbidden}"`)
      }
      if (tc.expectedHref) {
        assert.equal(
          html.includes(`href="${tc.expectedHref}"`),
          true,
          `${mode} mode missing href ${tc.expectedHref}`
        )
      }
      if (tc.expectedHref === null) {
        assert.equal(html.includes('drive.google.com'), false)
      }
    }
  }

  // Direct verification of shared badges & Drive link components used across Search, Dashboard, Preview Modal & Details
  const clearedBadgesHtml = renderToStaticMarkup(
    React.createElement(MediaRightsBadges, {
      usageRightsStatus: 'cleared',
      externalUseStatus: 'not_approved',
      rightsVerified: true,
      reviewStatus: 'verified',
    })
  )
  assert.equal(clearedBadgesHtml.includes('Rights cleared'), true)
  assert.equal(clearedBadgesHtml.includes('External-use approval required'), true)
  assert.equal(clearedBadgesHtml.includes('External use approved'), false)

  const invalidSourceHtml = renderToStaticMarkup(
    React.createElement(OriginalDriveLink, {
      source: {
        drive_file_id: 'invalid',
        drive_url: 'https://drive.google.com/file/d/invalid/view',
        source_provider: 'google_drive',
      },
    })
  )
  assert.equal(invalidSourceHtml.includes('Original source unavailable'), true)
  assert.equal(invalidSourceHtml.includes('<a '), false)
})

test('All image-result frontend components consume shared rights and source-link helpers consistently', () => {
  const componentFiles = [
    'src/components/media/MediaCard.tsx',
    'src/components/layout/GlobalSearchModal.tsx',
    'src/pages/Dashboard.tsx',
    'src/pages/MediaLibrary.tsx',
    'src/pages/MediaDetails.tsx',
    'src/components/facts/FactualAnswerPanel.tsx',
  ]
  for (const relPath of componentFiles) {
    const content = fs.readFileSync(path.resolve(process.cwd(), relPath), 'utf-8')
    assert.equal(
      content.includes('MediaRightsBadges') &&
        (content.includes('OriginalDriveLink') || content.includes('Open Original in Google Drive')),
      true,
      `${relPath} must use consistent Task 2 rights and Drive source display helpers`
    )
  }
})

test('Production frontend environment configures Render backend URL', () => {
  const prodEnvPath = path.resolve(process.cwd(), '.env.production')
  assert.equal(fs.existsSync(prodEnvPath), true)
  const content = fs.readFileSync(prodEnvPath, 'utf-8')
  assert.match(content, /VITE_API_BASE_URL\s*=\s*"?https:\/\/cws-smart-archive-api\.onrender\.com"?/)
})

test('AuthenticatedMediaImage never renders expired googleusercontent storage URLs and provides loading/retry handling', async () => {
  const { AuthenticatedMediaImage, resolveMediaPreviewEndpoint } = await import(
    '../src/components/media/AuthenticatedMediaImage'
  )

  const expiredDriveItem = makeSampleMedia({
    id: 'drive-img-01',
    thumbnail_url: 'https://lh3.googleusercontent.com/drive-storage/EXPIRED_URL=s220',
    preview_url: 'https://lh3.googleusercontent.com/drive-storage/EXPIRED_URL=s220',
    thumbnail_endpoint: '/api/media/drive-img-01/content?variant=thumbnail',
    preview_endpoint: '/api/media/drive-img-01/content?variant=preview',
  })

  assert.equal(
    resolveMediaPreviewEndpoint(expiredDriveItem, 'thumbnail'),
    '/api/media/drive-img-01/content?variant=thumbnail'
  )
  assert.equal(
    resolveMediaPreviewEndpoint(expiredDriveItem, 'preview'),
    '/api/media/drive-img-01/content?variant=preview'
  )

  // Ensure loading placeholder renders cleanly without leaking expired Drive CDN URL in markup
  const ssrHtml = renderToStaticMarkup(
    React.createElement(AuthenticatedMediaImage, {
      item: expiredDriveItem,
      variant: 'thumbnail',
      alt: 'Drive preview',
    })
  )
  assert.equal(ssrHtml.includes('lh3.googleusercontent.com/drive-storage/'), false)
  assert.equal(ssrHtml.includes('cws-media-spinner'), true)
  assert.equal(ssrHtml.includes('Loading preview...'), true)

  for (const relPath of [
    'src/components/media/MediaCard.tsx',
    'src/pages/MediaLibrary.tsx',
    'src/pages/MediaDetails.tsx',
    'src/pages/Dashboard.tsx',
    'src/components/layout/GlobalSearchModal.tsx',
  ]) {
    const content = fs.readFileSync(path.resolve(process.cwd(), relPath), 'utf-8')
    assert.equal(
      content.includes('AuthenticatedMediaImage'),
      true,
      `${relPath} must use AuthenticatedMediaImage`
    )
  }
})
