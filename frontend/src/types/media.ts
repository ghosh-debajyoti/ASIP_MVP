export type MediaType = 'image' | 'video'
export type ReviewStatus = 'pending' | 'verified'
export type UsageRightsStatus =
  | 'cleared'
  | 'restricted'
  | 'unclear'
  | 'unknown'
  | 'pending_verification'
  | 'known'
export type ExternalUseStatus = 'blocked' | 'not_approved' | 'approved'
export type AIAnalysisStatus = 'not_analyzed' | 'processing' | 'completed' | 'uncertain' | 'failed'

export const CLASSIFICATION_CATEGORIES = [
  'Research Friendly',
  'Social Media Friendly',
  'Professional',
  'Educational',
  'Marketing & Advertising',
  'Personal',
  'Nature & Wildlife',
  'Documents & Screenshots',
  'Events & Photography',
  'Creative & Design',
] as const

export interface AICategoryPrediction {
  name: string
  confidence: number
}

export interface AIWildlifeMetadata {
  description?: string | null
  wildlife_metadata?: {
    species_common?: string | null
    species_scientific?: string | null
    behaviour?: string | null
    habitat?: string | null
    location?: string | null
    capture_date?: string | null
    research_context?: string | null
  } | null
  objects_and_scenes?: Array<{ name: string; confidence: number }>
  visual_characteristics?: string[]
  keywords?: string[]
  image_quality?: {
    quality?: string
    composition?: string
    clarity_score?: number
  } | null
  uncertain?: boolean
  uncertainty_reason?: string | null
  cloud_vision?: {
    provider: string
    features_used: string[]
    labels: Array<{ name: string; confidence: number; topicality?: number }>
    objects: Array<{
      name: string
      confidence: number
      bounding_box?: Array<{ x: number; y: number }>
    }>
    dominant_colors?: Array<{ hex: string; score: number; pixel_fraction: number }>
    extracted_text?: string | null
    review_required?: boolean
  } | null
}

export interface TagSuggestion {
  id: string
  name: string
  source: 'ai' | 'manual' | 'exif' | 'imported'
  category?: string | null
  confidence?: number | null
  status: 'suggested' | 'approved' | 'rejected'
  reviewedBy?: string | null
  reviewedAt?: string | null
}

export interface MediaItem {
  id: string
  drive_file_id: string
  source_provider?: string | null
  parent_folder_id?: string | null
  file_name: string
  drive_url: string
  original_url?: string | null
  source_available?: boolean
  thumbnail_url: string
  preview_url?: string | null
  thumbnail_endpoint?: string | null
  preview_endpoint?: string | null
  mime_type: string
  media_type: MediaType
  file_size_bytes?: number | null
  description: string
  species_common?: string | null
  species_scientific?: string | null
  location?: string | null
  capture_date?: string | null
  photographer?: string | null
  programme?: string | null
  keywords: string[]
  ai_suggested_tags: string[]
  verified_tags: string[]
  detailed_tags?: TagSuggestion[]
  review_status: ReviewStatus
  ai_analysis_status: AIAnalysisStatus
  ai_model?: string | null
  ai_processing_ms?: number | null
  ai_analyzed_at?: string | null
  ai_error_message?: string | null
  ai_categories: AICategoryPrediction[]
  ai_wildlife_metadata?: AIWildlifeMetadata | null
  usage_rights_status: UsageRightsStatus
  usage_license?: string | null
  credit_requirements?: string | null
  consent_status?: string | null
  copyright_holder?: string | null
  usage_restrictions?: string | null
  rights_source?: string | null
  rights_notes?: string | null
  rights_verified?: boolean
  rights_verified_by?: string | null
  rights_verified_at?: string | null
  external_use_eligible?: boolean
  external_use_status?: ExternalUseStatus
  external_use_block_reason?: string | null
  external_use_approved_by?: string | null
  external_use_approved_at?: string | null
  owner_user_id?: string | null
  drive_connection_id?: string | null
  is_shared?: boolean
  source_created_at?: string | null
  source_modified_at?: string | null
  last_synced_at?: string | null
  created_at: string
  updated_at: string
}

export interface MediaSourceDetails {
  success: boolean
  media_id: string
  source_provider?: string | null
  drive_file_id?: string | null
  file_name: string
  mime_type: string
  parent_folder_id?: string | null
  original_url?: string | null
  url_source: 'webview_link' | 'drive_file_id' | 'unavailable'
  source_available: boolean
  accessibility_status:
    | 'verified'
    | 'reference_only'
    | 'missing_reference'
    | 'not_found'
    | 'permission_denied'
    | 'expired'
    | 'connection_missing'
    | 'unavailable'
  status_message: string
  auth_mode: 'oauth' | 'api_key' | 'none'
  source_created_at?: string | null
  source_modified_at?: string | null
  last_synced_at?: string | null
}

export interface RightsAuditEntry {
  id: string
  action: string
  action_label: string
  changed_by: string
  changed_by_role: string
  previous_status?: string | null
  new_status?: string | null
  reason?: string | null
  timestamp: string
  details?: string | null
}

export interface MediaRightsHistoryResponse {
  success: boolean
  media_id: string
  items: RightsAuditEntry[]
  total: number
}

export interface MediaRightsUpdatePayload {
  usage_rights_status: Exclude<UsageRightsStatus, 'known'>
  copyright_holder?: string
  usage_license?: string
  usage_restrictions?: string
  credit_requirements?: string
  consent_status?: string
  rights_source?: string
  rights_notes?: string
  reason?: string
}

export interface ExternalMediaExportResponse {
  success: boolean
  media_id: string
  drive_file_id: string
  file_name: string
  mime_type: string
  original_url?: string | null
  usage_rights_status: string
  copyright_holder?: string | null
  usage_license?: string | null
  credit_requirements?: string | null
  usage_restrictions?: string | null
  rights_source?: string | null
  rights_verified_by?: string | null
  rights_verified_at?: string | null
  external_use_approved_by?: string | null
  external_use_approved_at?: string | null
  verified_tags: string[]
}

export interface MediaFilterOptions {
  species: string[]
  locations: string[]
  photographers: string[]
  programmes: string[]
  categories: string[]
  total_accessible: number
}

export interface MediaFilterParams {
  search?: string
  category?: string
  mediaType?: MediaType | 'all'
  species?: string
  location?: string
  dateFrom?: string
  dateTo?: string
  photographer?: string
  programme?: string
  reviewStatus?: ReviewStatus | 'all'
  usageRights?: UsageRightsStatus | 'all'
  sortBy?: 'newest_capture' | 'oldest_capture' | 'recently_indexed' | 'recently_updated' | 'name_asc'
  page?: number
  pageSize?: number
}
