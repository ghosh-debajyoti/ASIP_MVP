import test from 'node:test'
import assert from 'node:assert/strict'
import {
  formatDistinctDate,
  getEvidenceStatusMeta,
  resolveFactSourceLink,
} from '../src/utils/factualAnswer'

test('Phase 5 evidence status metadata maps all five sufficiency outcomes cleanly', () => {
  assert.equal(getEvidenceStatusMeta('supported').label, 'Verified Evidence')
  assert.equal(getEvidenceStatusMeta('conflicting_evidence').label, 'Conflicting Evidence')
  assert.equal(getEvidenceStatusMeta('insufficient_evidence').label, 'Insufficient Evidence')
  assert.equal(getEvidenceStatusMeta('source_inaccessible').label, 'Source Inaccessible')
  assert.equal(getEvidenceStatusMeta('no_evidence_found').label, 'No Evidence Found')
  assert.equal(getEvidenceStatusMeta('unexpected').status, 'no_evidence_found')
})

test('Phase 4 date formatting preserves unavailable dates without fabricating values', () => {
  assert.equal(formatDistinctDate(null), 'Date unavailable')
  assert.equal(formatDistinctDate(''), 'Date unavailable')
  assert.equal(formatDistinctDate('2024-07-15'), '2024-07-15')
  assert.equal(formatDistinctDate('2024-08-01T10:30:00+00:00'), '2024-08-01')
})

test('Phase 4 source link resolver never fabricates invalid or missing source URLs', () => {
  const valid = resolveFactSourceLink({
    original_url: 'https://drive.google.com/file/d/1ValidFact99/view',
    source_available: true,
  })
  assert.equal(valid.available, true)
  assert.equal(valid.url, 'https://drive.google.com/file/d/1ValidFact99/view')

  const fallbackDriveId = resolveFactSourceLink({
    source_url: '',
    source_drive_file_id: '1DriveFactId88',
  })
  assert.equal(fallbackDriveId.available, true)
  assert.equal(fallbackDriveId.url, 'https://drive.google.com/file/d/1DriveFactId88/view')

  const missing = resolveFactSourceLink({
    source_url: 'unavailable',
    source_drive_file_id: 'x',
  })
  assert.equal(missing.available, false)
  assert.equal(missing.url, null)
  assert.equal(missing.label, 'Original source unavailable')

  const blocked = resolveFactSourceLink({
    original_url: 'https://drive.google.com/file/d/1BlockedDoc/view',
    source_available: false,
  })
  assert.equal(blocked.available, false)
  assert.equal(blocked.label, 'Original source unavailable')
})
