export type FactStatus = 'approved' | 'pending' | 'outdated' | 'unapproved' | 'unknown'
export type FactCategory = 'Programme' | 'Statistics' | 'Conservation' | 'Organisation'

export type EvidenceStatus =
  | 'supported'
  | 'insufficient_evidence'
  | 'no_evidence_found'
  | 'conflicting_evidence'
  | 'source_inaccessible'

export interface FactItem {
  id: string
  title: string
  fact_value: string
  description: string
  category: FactCategory
  reporting_period: string
  source_document_name: string
  source_drive_file_id?: string
  source_url: string
  original_url?: string | null
  source_available?: boolean
  display_url?: string
  source_published_at?: string | null
  display_publication_date?: string
  source_modified_at?: string | null
  display_modified_date?: string
  source_indexed_at?: string | null
  archive_ingested_at?: string | null
  supporting_excerpt?: string | null
  approval_status: FactStatus
  approved_by?: string
  approved_at?: string
  last_reviewed_at?: string
  created_at: string
  updated_at: string
}

export interface FactFilterParams {
  search?: string
  category?: FactCategory | 'all'
  approvalStatus?: FactStatus | 'all'
  reportingPeriod?: string
  sortBy?: 'recently_updated' | 'title_asc' | 'period_desc'
  page?: number
  pageSize?: number
}

export interface EvidenceSourceAttribution {
  source_id: string
  source_type: 'approved_fact' | 'verified_media'
  approval_status?: string | null
  title: string
  record_title: string
  source_provider?: string | null
  drive_file_id?: string | null
  original_url?: string | null
  source_available: boolean
  display_url: string
  accessibility_status: string
  accessibility_message?: string | null
  publication_date?: string | null
  display_publication_date: string
  source_modified_at?: string | null
  display_modified_date: string
  source_indexed_at?: string | null
  archive_ingested_at?: string | null
  supporting_excerpt?: string | null
  reporting_period?: string | null
  approved_by?: string | null
  approved_at?: string | null
  usage_rights_status?: string | null
  external_use_status?: string | null
}

export interface DocumentedClaim {
  claim_id: string
  statement: string
  category: string
  reporting_period?: string | null
  supporting_excerpt?: string | null
  source_ids: string[]
}

export interface ConflictDetail {
  topic: string
  summary: string
  conflicting_fact_ids: string[]
  values: string[]
}

export interface FactualAnswerResponse {
  success: boolean
  question: string
  evidence_status: EvidenceStatus
  sufficient_evidence: boolean
  sufficiency_reason?: string | null
  answer_summary: string
  fallback_message?: string | null
  documented_facts: DocumentedClaim[]
  sources: EvidenceSourceAttribution[]
  conflicts: ConflictDetail[]
  missing_details: string[]
  recommended_evidence?: string | null
  generated_by: string
}

export interface FactSourceDocumentSummary {
  document_key: string
  document_id?: string
  source_document_name: string
  source_drive_file_id?: string | null
  original_url?: string | null
  source_available: boolean
  display_url: string
  indexing_status?: string
  approval_status: FactStatus
  usable_for_answers: boolean
  restricted_access: boolean
  source_attribution?: string | null
  fact_count: number
  fact_ids: string[]
  categories: string[]
  reporting_periods: string[]
  source_published_at?: string | null
  display_publication_date: string
  source_modified_at?: string | null
  display_modified_date: string
  source_indexed_at?: string | null
  archive_ingested_at?: string | null
  approved_by?: string | null
  approved_at?: string | null
  sample_excerpts: string[]
}

export interface FactSourceDocumentsResponse {
  success: boolean
  documents: FactSourceDocumentSummary[]
  approved_count: number
  excluded_count: number
  status_breakdown?: Record<string, number>
}

export interface FactCreatePayload {
  title: string
  fact_value: string
  description?: string
  category: FactCategory | string
  reporting_period: string
  source_document_name: string
  source_drive_file_id?: string
  source_url: string
  source_published_at?: string
  source_modified_at?: string
  source_indexed_at?: string
  supporting_excerpt?: string
}

export interface FactExtractPayload {
  source_document_name: string
  document_text: string
  category: FactCategory | string
  reporting_period: string
  source_drive_file_id?: string
  source_url: string
  source_published_at?: string
  source_modified_at?: string
  max_candidates?: number
}

export interface FactExtractResponse {
  success: boolean
  extracted_count: number
  skipped_duplicates?: number
  items: FactItem[]
}
