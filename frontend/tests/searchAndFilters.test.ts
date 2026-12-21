import test from 'node:test'
import assert from 'node:assert/strict'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { MediaFilters } from '../src/components/media/MediaFilters'
import { MediaCard } from '../src/components/media/MediaCard'
import { buildMediaListEndpoint } from '../src/utils/mediaQuery'
import { MediaFilterOptions, MediaFilterParams, MediaItem } from '../src/types/media'

const EMPTY_OPTIONS: MediaFilterOptions = {
  species: [],
  locations: [],
  photographers: [],
  programmes: [],
  categories: [],
  total_accessible: 0,
}

const SAMPLE_OPTIONS: MediaFilterOptions = {
  species: ['Asian Elephant', 'Bengal Tiger', 'Panthera tigris'],
  locations: ['Bandipur Reserve', 'Kabini Backwaters'],
  photographers: ['Ananya Rao', 'Rohan Kulkarni'],
  programmes: ['Carnivore Corridor Study', 'Human-Elephant Coexistence'],
  categories: ['Educational', 'Nature & Wildlife', 'Research Friendly'],
  total_accessible: 3,
}

const DEFAULT_FILTERS: MediaFilterParams = {
  search: '',
  category: 'all',
  species: 'all',
  location: 'all',
  photographer: 'all',
  programme: 'all',
  mediaType: 'all',
  reviewStatus: 'all',
  usageRights: 'all',
  dateFrom: '',
  dateTo: '',
  sortBy: 'recently_indexed',
  page: 1,
  pageSize: 12,
}

test('Task 3 MediaFilters exposes species, location, photographer, programme, and existing filters without fake options', () => {
  const emptyHtml = renderToStaticMarkup(
    React.createElement(MediaFilters, {
      filters: DEFAULT_FILTERS,
      filterOptions: EMPTY_OPTIONS,
      onFilterChange: () => {},
      onReset: () => {},
      viewMode: 'grid',
      onViewModeChange: () => {},
      totalResults: 0,
    })
  )

  for (const label of [
    'aria-label="Filter by species"',
    'aria-label="Filter by location"',
    'aria-label="Filter by photographer"',
    'aria-label="Filter by programme"',
    'aria-label="Filter by category"',
    'aria-label="Filter by media type"',
    'aria-label="Filter by review status"',
    'aria-label="Filter by usage rights status"',
    'aria-label="Capture date from"',
    'aria-label="Capture date to"',
  ]) {
    assert.equal(emptyHtml.includes(label), true, `Missing control ${label}`)
  }

  // Must not fabricate hardcoded species/locations/photographers/programmes when index has none
  assert.equal(emptyHtml.includes('Species: All (none recorded)'), true)
  assert.equal(emptyHtml.includes('Location: All (none recorded)'), true)
  assert.equal(emptyHtml.includes('Photographer: All (none recorded)'), true)
  assert.equal(emptyHtml.includes('Programme: All (none recorded)'), true)
  assert.equal(emptyHtml.includes('Category: All (none recorded)'), true)
  assert.equal(emptyHtml.includes('Bengal Tiger'), false)

  // Honest plain-word search guidance must be shown
  assert.equal(emptyHtml.includes('Plain-word search matches recorded metadata:'), true)
  assert.equal(emptyHtml.includes('does not search raw image pixels or OCR text'), true)

  // Real indexed options render faithfully and active filters show Reset button
  const activeHtml = renderToStaticMarkup(
    React.createElement(MediaFilters, {
      filters: {
        ...DEFAULT_FILTERS,
        search: 'tiger',
        species: 'Bengal Tiger',
        location: 'Bandipur Reserve',
        photographer: 'Ananya Rao',
        programme: 'Carnivore Corridor Study',
        category: 'Nature & Wildlife',
      },
      filterOptions: SAMPLE_OPTIONS,
      onFilterChange: () => {},
      onReset: () => {},
      viewMode: 'grid',
      onViewModeChange: () => {},
      totalResults: 1,
    })
  )

  for (const expectedOpt of [
    'Bengal Tiger',
    'Bandipur Reserve',
    'Ananya Rao',
    'Carnivore Corridor Study',
    'Nature &amp; Wildlife',
    'Reset Filters',
  ]) {
    assert.equal(activeHtml.includes(expectedOpt), true, `Missing recorded option or reset: ${expectedOpt}`)
  }
})

test('Task 3 MediaCard visibly separates human-verified tags from AI-suggested tags and AI categories', () => {
  const sampleItem: MediaItem = {
    id: 'med-t3-ui-01',
    drive_file_id: '1ValidT3DriveUi01',
    source_provider: 'google_drive',
    file_name: 'T3_UI_TEST.jpg',
    drive_url: 'https://drive.google.com/file/d/1ValidT3DriveUi01/view',
    original_url: 'https://drive.google.com/file/d/1ValidT3DriveUi01/view',
    source_available: true,
    thumbnail_url: 'https://example.com/t3.jpg',
    mime_type: 'image/jpeg',
    media_type: 'image',
    description: 'Sample frame',
    species_common: 'Bengal Tiger',
    location: 'Bandipur',
    capture_date: '2025-02-10',
    keywords: ['night_cam'],
    ai_suggested_tags: ['ai_trail_silhouette'],
    verified_tags: ['verified_corridor_tag'],
    review_status: 'pending',
    ai_analysis_status: 'completed',
    ai_categories: [{ name: 'Nature & Wildlife', confidence: 0.94 }],
    usage_rights_status: 'unknown',
    rights_verified: false,
    external_use_eligible: false,
    external_use_status: 'blocked',
    created_at: '2025-02-10T00:00:00Z',
    updated_at: '2025-02-10T00:00:00Z',
  }

  for (const mode of ['grid', 'list'] as const) {
    const html = renderToStaticMarkup(
      React.createElement(
        MemoryRouter,
        null,
        React.createElement(MediaCard, { item: sampleItem, viewMode: mode })
      )
    )
    assert.equal(html.includes('AI category: Nature &amp; Wildlife'), true)
    assert.equal(html.includes('verified_corridor_tag'), true)
    assert.equal(html.includes('AI suggested: ai_trail_silhouette'), true)
    assert.equal(html.includes('Usage rights not recorded'), true)
    assert.equal(html.includes('Open Original in Google Drive'), true)
  }
})

test('Task 3 buildMediaListEndpoint serializes exact backend parameters and omits default all values', () => {
  const endpoint = buildMediaListEndpoint({
    search: '  Bengal tiger  ',
    category: 'all',
    mediaType: 'image',
    species: 'Bengal Tiger',
    location: 'Bandipur Reserve',
    photographer: 'all',
    programme: 'Carnivore Corridor Study',
    reviewStatus: 'verified',
    usageRights: 'cleared',
    dateFrom: '2025-01-01',
    dateTo: '2025-12-31',
    sortBy: 'newest_capture',
    page: 2,
    pageSize: 12,
  })
  assert.equal(endpoint.startsWith('/api/media?'), true)
  const query = new URLSearchParams(endpoint.split('?')[1])

  assert.equal(query.get('search'), 'Bengal tiger')
  assert.equal(query.get('category'), null)
  assert.equal(query.get('photographer'), null)
  assert.equal(query.get('species'), 'Bengal Tiger')
  assert.equal(query.get('location'), 'Bandipur Reserve')
  assert.equal(query.get('programme'), 'Carnivore Corridor Study')
  assert.equal(query.get('media_type'), 'image')
  assert.equal(query.get('review_status'), 'verified')
  assert.equal(query.get('usage_rights'), 'cleared')
  assert.equal(query.get('date_from'), '2025-01-01')
  assert.equal(query.get('date_to'), '2025-12-31')
  assert.equal(query.get('sort_by'), 'newest_capture')
  assert.equal(query.get('page'), '2')
  assert.equal(query.get('page_size'), '12')

  const withCategory = buildMediaListEndpoint({ category: 'Nature & Wildlife', page: 1 })
  assert.equal(new URLSearchParams(withCategory.split('?')[1]).get('category'), 'Nature & Wildlife')
})
