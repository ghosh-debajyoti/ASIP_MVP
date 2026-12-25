import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import {
  formatDistinctDate,
  getEvidenceStatusMeta,
  resolveFactSourceLink,
} from '../src/utils/factualAnswer'
import { buildFactsListEndpoint } from '../src/services/facts.service'
import { FactualAnswerPanel } from '../src/components/facts/FactualAnswerPanel'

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

test('Milestone 2 Fact Lookup query serializer builds accurate filter params and preserves selection UI', () => {
  const url = buildFactsListEndpoint({
    search: '  Bengal Tiger  ',
    category: 'Conservation',
    approvalStatus: 'approved',
    reportingPeriod: '2024',
    sortBy: 'title_asc',
    page: 1,
    pageSize: 25,
  })
  assert.equal(url.startsWith('/api/facts?'), true)
  const qs = new URLSearchParams(url.split('?')[1])
  assert.equal(qs.get('search'), 'Bengal Tiger')
  assert.equal(qs.get('category'), 'Conservation')
  assert.equal(qs.get('approval_status'), 'approved')
  assert.equal(qs.get('reporting_period'), '2024')
  assert.equal(qs.get('sort_by'), 'title_asc')
  assert.equal(qs.get('page_size'), '25')

  assert.equal(buildFactsListEndpoint({ category: 'all', approvalStatus: 'all' }), '/api/facts')
})

test('Milestone 2 FactualAnswerPanel renders supported evidence, source attribution, approval status, and uncertainty state cleanly', () => {
  const panelHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      null,
      React.createElement(FactualAnswerPanel, {
        selectedDocumentNames: ['Western Ghats Monograph #14', 'CWS Trust Deed'],
        quickQueries: ['What does Western Ghats Monograph #14 report?'],
        initialResult: {
          success: true,
          question: 'What does the approved document say about the tiger?',
          evidence_status: 'supported',
          sufficient_evidence: true,
          sufficiency_reason: null,
          answer_summary: '42 transects recorded Bengal tiger habitat in teak-bamboo forest.',
          fallback_message: null,
          documented_facts: [
            {
              claim_id: 'claim-1',
              statement: 'Bengal tiger recorded at 42 transects.',
              category: 'Conservation',
              reporting_period: '2024',
              supporting_excerpt: 'Section 2: Bengal tiger recorded at 42 transects in teak-bamboo forest.',
              source_ids: ['fact-1'],
            },
          ],
          sources: [
            {
              source_id: 'fact-1',
              source_type: 'approved_fact',
              approval_status: 'approved',
              title: 'Western Ghats Tiger Baseline 2024',
              record_title: 'Tiger Transect Density',
              source_provider: 'google_drive',
              drive_file_id: '1ApprovedTigerDoc2024',
              original_url: 'https://drive.google.com/file/d/1ApprovedTigerDoc2024/view',
              source_available: true,
              display_url: 'https://drive.google.com/file/d/1ApprovedTigerDoc2024/view',
              accessibility_status: 'reference_only',
              publication_date: '2024-10-12',
              display_publication_date: '2024-10-12',
              source_modified_at: null,
              display_modified_date: 'Date unavailable',
              supporting_excerpt: 'Section 2: Bengal tiger recorded at 42 transects in teak-bamboo forest.',
              reporting_period: '2024',
              approved_by: 'Dr. V. Menon',
            },
          ],
          conflicts: [],
          missing_details: [],
          recommended_evidence: null,
          generated_by: 'grounded_archive_retrieval',
        },
      })
    )
  )

  for (const expected of [
    'aria-label="Fact lookup query"',
    'Search Facts',
    'Scope: 2 selected approved source(s)',
    'Search Query:',
    'What does Western Ghats Monograph #14 report?',
    'Verified Answer (Approved Sources Only)',
    'Western Ghats Tiger Baseline 2024',
    'Approval: Approved',
    'by Dr. V. Menon',
    'Section 2: Bengal tiger recorded at 42 transects in teak-bamboo forest.',
    'Publication Date: <strong class="text-slate-800">2024-10-12</strong>',
    'Open Original in Google Drive',
    'href="https://drive.google.com/file/d/1ApprovedTigerDoc2024/view"',
  ]) {
    assert.equal(panelHtml.includes(expected), true, `Missing rendered text: ${expected}`)
  }

  // Supported answer without publication date shows explicit 'Date unavailable' without substituting reporting_period or ingestion date
  const undatedSupportedHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      null,
      React.createElement(FactualAnswerPanel, {
        initialResult: {
          success: true,
          question: 'How many Malabar Civet sightings were logged?',
          evidence_status: 'supported',
          sufficient_evidence: true,
          sufficiency_reason: null,
          answer_summary: '2 nocturnal sightings logged in lowlands.',
          fallback_message: null,
          documented_facts: [],
          sources: [
            {
              source_id: 'fact-undated',
              source_type: 'approved_fact',
              approval_status: 'approved',
              title: 'Malabar Lowlands Compendium',
              record_title: 'Malabar Civet Sightings',
              source_provider: 'google_drive',
              drive_file_id: '1MalabarCompendium01',
              original_url: 'https://drive.google.com/file/d/1MalabarCompendium01/view',
              source_available: true,
              display_url: 'https://drive.google.com/file/d/1MalabarCompendium01/view',
              accessibility_status: 'reference_only',
              publication_date: null,
              display_publication_date: 'Date unavailable',
              source_modified_at: null,
              display_modified_date: 'Date unavailable',
              archive_ingested_at: '2025-02-14T10:00:00Z',
              supporting_excerpt: '2 verified nocturnal sightings logged in lowlands.',
              reporting_period: '2023-2024',
              approved_by: 'Dr. R. Nair',
            },
          ],
          conflicts: [],
          missing_details: [],
          recommended_evidence: null,
          generated_by: 'grounded_archive_retrieval',
        },
      })
    )
  )
  assert.equal(undatedSupportedHtml.includes('Publication Date: </span><strong'), false)
  assert.equal(
    undatedSupportedHtml.includes('Publication Date: <strong class="text-amber-700">Date unavailable</strong>'),
    true
  )
  assert.equal(undatedSupportedHtml.includes('Publication Date: <strong class="text-slate-800">2023-2024'), false)
  assert.equal(
    undatedSupportedHtml.includes('Supporting Excerpt: &quot;2 verified nocturnal sightings logged in lowlands.&quot;'),
    true
  )

  const uncertainHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      null,
      React.createElement(FactualAnswerPanel, {
        initialResult: {
          success: true,
          question: 'What is the snow leopard count?',
          evidence_status: 'conflicting_evidence',
          sufficient_evidence: false,
          sufficiency_reason: 'conflicting_approved_facts',
          answer_summary: 'I do not know.',
          fallback_message: 'I do not know.',
          documented_facts: [
            {
              claim_id: 'claim-leak',
              statement: 'Should never display when insufficient',
              category: 'Statistics',
              source_ids: ['f-x'],
            },
          ],
          sources: [
            {
              source_id: 'f-x',
              source_type: 'approved_fact',
              approval_status: 'approved',
              title: 'Misleading Source Title',
              record_title: 'Misleading Record',
              source_provider: 'google_drive',
              source_available: true,
              display_url: 'https://drive.google.com/file/d/1Misleading/view',
              accessibility_status: 'reference_only',
              display_publication_date: '2024-01-01',
              display_modified_date: 'Date unavailable',
            },
          ],
          conflicts: [],
          missing_details: ['Human editorial reconciliation is needed.'],
          recommended_evidence: 'Reconcile conflicting sources.',
          generated_by: 'grounded_archive_retrieval',
        },
      })
    )
  )

  assert.equal(uncertainHtml.includes('I do not know.'), true)
  assert.equal(uncertainHtml.includes('Verified Answer (Approved Sources Only)'), false)
  assert.equal(uncertainHtml.includes('Misleading Source Title'), false)
  assert.equal(uncertainHtml.includes('Should never display when insufficient'), false)
  assert.equal(uncertainHtml.includes('Source Attribution &amp; Dates'), false)
})

test('Milestone 2 SourceDocumentsPanel covers loading, error+retry, empty, and approved/excluded states', async () => {
  const { SourceDocumentsPanel } = await import('../src/components/facts/SourceDocumentsPanel')

  const loadingHtml = renderToStaticMarkup(
    React.createElement(SourceDocumentsPanel, {
      approvedDocs: [],
      excludedDocs: [],
      selectedDocs: [],
      isLoading: true,
      isError: false,
      isViewer: false,
      onToggleDoc: () => {},
      onRetry: () => {},
    })
  )
  assert.equal(loadingHtml.includes('Loading indexed source documents...'), true)

  const errorHtml = renderToStaticMarkup(
    React.createElement(SourceDocumentsPanel, {
      approvedDocs: [],
      excludedDocs: [],
      selectedDocs: [],
      isLoading: false,
      isError: true,
      errorMessage: "Fact with identifier 'documents' was not found.",
      isViewer: false,
      onToggleDoc: () => {},
      onRetry: () => {},
    })
  )
  assert.equal(errorHtml.includes('Unable to load source documents'), true)
  assert.equal(errorHtml.includes('Fact with identifier &#x27;documents&#x27; was not found.'), true)
  assert.equal(errorHtml.includes('Retry Loading Sources'), true)
  assert.equal(errorHtml.includes('No Approved Source Documents'), false)

  const emptyHtml = renderToStaticMarkup(
    React.createElement(SourceDocumentsPanel, {
      approvedDocs: [],
      excludedDocs: [],
      selectedDocs: [],
      isLoading: false,
      isError: false,
      isViewer: true,
      onToggleDoc: () => {},
      onRetry: () => {},
    })
  )
  assert.equal(
    emptyHtml.includes(
      'No approved source documents are currently available. Approve an eligible document before searching its facts.'
    ),
    true
  )

  const successHtml = renderToStaticMarkup(
    React.createElement(SourceDocumentsPanel, {
      approvedDocs: [
        {
          document_key: 'approved-doc-1',
          document_id: 'approved-doc-1',
          source_document_name: 'Western Ghats Tiger Baseline 2024',
          approval_status: 'approved',
          indexing_status: 'indexed',
          usable_for_answers: true,
          restricted_access: false,
          fact_count: 3,
          fact_ids: ['fact-1', 'fact-2', 'fact-3'],
          source_provider: 'google_drive',
          source_drive_file_id: '1ApprovedTigerDoc2024',
          source_url: 'https://drive.google.com/file/d/1ApprovedTigerDoc2024/view',
          original_url: 'https://drive.google.com/file/d/1ApprovedTigerDoc2024/view',
          source_available: true,
          display_url: 'https://drive.google.com/file/d/1ApprovedTigerDoc2024/view',
          source_attribution: 'Conservation • 2024 Field Season',
          source_published_at: '2024-10-12',
          display_publication_date: '2024-10-12',
          source_modified_at: null,
          display_modified_date: 'Date unavailable',
        },
      ],
      excludedDocs: [
        {
          document_key: 'pending-doc-2',
          document_id: 'pending-doc-2',
          source_document_name: 'Draft Elephant Corridor Notes',
          approval_status: 'pending',
          indexing_status: 'indexed',
          usable_for_answers: false,
          restricted_access: false,
          fact_count: 1,
          fact_ids: ['fact-5'],
          source_provider: 'google_drive',
          source_drive_file_id: null,
          source_url: null,
          original_url: null,
          source_available: false,
          display_url: 'Original source unavailable',
          source_attribution: null,
          source_published_at: null,
          display_publication_date: 'Date unavailable',
          source_modified_at: null,
          display_modified_date: 'Date unavailable',
        },
      ],
      selectedDocs: ['Western Ghats Tiger Baseline 2024'],
      isLoading: false,
      isError: false,
      isViewer: false,
      onToggleDoc: () => {},
      onRetry: () => {},
    })
  )
  for (const expected of [
    'Western Ghats Tiger Baseline 2024',
    'Approved',
    'Indexed',
    '3 facts',
    'Conservation • 2024 Field Season',
    'Source Date: 2024-10-12',
    'Excluded from Answers (1)',
    'Draft Elephant Corridor Notes',
    'Pending Review (Excluded)',
  ]) {
    assert.equal(successHtml.includes(expected), true, `Missing SourceDocumentsPanel text: ${expected}`)
  }
})

test('Milestone 2 FactLookup route and navigation links are integrated cleanly into prototype', () => {
  const appSource = fs.readFileSync(path.resolve(process.cwd(), 'src/App.tsx'), 'utf-8')
  const sidebarSource = fs.readFileSync(path.resolve(process.cwd(), 'src/components/layout/Sidebar.tsx'), 'utf-8')
  const factLookupSource = fs.readFileSync(path.resolve(process.cwd(), 'src/pages/FactLookup.tsx'), 'utf-8')
  const panelSource = fs.readFileSync(
    path.resolve(process.cwd(), 'src/components/facts/SourceDocumentsPanel.tsx'),
    'utf-8'
  )
  const answerPanelSource = fs.readFileSync(
    path.resolve(process.cwd(), 'src/components/facts/FactualAnswerPanel.tsx'),
    'utf-8'
  )

  assert.equal(appSource.includes('/facts'), true)
  assert.equal(appSource.includes('FactLookup'), true)
  assert.equal(sidebarSource.includes('/facts'), true)
  assert.equal(sidebarSource.includes('Fact Lookup'), true)
  assert.equal(factLookupSource.includes('SourceDocumentsPanel'), true)
  assert.equal(factLookupSource.includes('Sources Unavailable'), true)
  assert.equal(panelSource.includes('Approved Source'), true)
  assert.equal(panelSource.includes('Excluded'), true)
  assert.equal(answerPanelSource.includes('setResult(null)'), true)
  assert.equal(answerPanelSource.includes('I do not know.'), true)
})
