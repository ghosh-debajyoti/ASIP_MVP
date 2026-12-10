import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { getRightsDisplayMeta, normalizeRightsStatus } from '../src/utils/rights'
import { getOriginalDriveSource } from '../src/utils/driveSource'

test('Phase 2 rights normalization never silently promotes unknown or legacy known to cleared', () => {
  assert.equal(normalizeRightsStatus(undefined), 'unknown')
  assert.equal(normalizeRightsStatus(null), 'unknown')
  assert.equal(normalizeRightsStatus(''), 'unknown')
  assert.equal(normalizeRightsStatus('known'), 'pending_verification')
  assert.equal(normalizeRightsStatus('pending_verification'), 'pending_verification')
  assert.equal(normalizeRightsStatus('unclear'), 'unclear')
  assert.equal(normalizeRightsStatus('restricted'), 'restricted')
  assert.equal(normalizeRightsStatus('cleared'), 'cleared')
  assert.equal(normalizeRightsStatus('unexpected_value'), 'unknown')
})

test('Phase 2 rights display metadata covers all five states clearly', () => {
  assert.equal(getRightsDisplayMeta('cleared').label, 'Cleared')
  assert.equal(getRightsDisplayMeta('cleared').badgeVariant, 'success')

  assert.equal(getRightsDisplayMeta('restricted').label, 'Restricted')
  assert.equal(getRightsDisplayMeta('restricted').badgeVariant, 'danger')

  assert.equal(getRightsDisplayMeta('unclear').label, 'Unclear')
  assert.equal(getRightsDisplayMeta('unclear').badgeVariant, 'warning')

  assert.equal(getRightsDisplayMeta('unknown').label, 'Unknown')
  assert.equal(getRightsDisplayMeta('unknown').badgeVariant, 'warning')

  assert.equal(getRightsDisplayMeta('pending_verification').label, 'Pending Verification')
  assert.equal(getRightsDisplayMeta('pending_verification').badgeVariant, 'info')
})

test('Phase 1 original Drive source resolver prefers webViewLink and never fabricates missing links', () => {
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
})

test('Production frontend environment configures Render backend URL', () => {
  const prodEnvPath = path.resolve(process.cwd(), '.env.production')
  assert.equal(fs.existsSync(prodEnvPath), true)
  const content = fs.readFileSync(prodEnvPath, 'utf-8')
  assert.match(content, /VITE_API_BASE_URL\s*=\s*"?https:\/\/cws-smart-archive-api\.onrender\.com"?/)
})
