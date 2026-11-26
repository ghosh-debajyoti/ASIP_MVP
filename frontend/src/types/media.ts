export type MediaType = 'image' | 'video'
export type ReviewStatus = 'pending' | 'verified'
export type UsageRightsStatus = 'known' | 'unknown' | 'restricted'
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
  file_name: string
  drive_url: string
  thumbnail_url: string
  preview_url?: string | null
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
  created_at: string
  updated_at: string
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
