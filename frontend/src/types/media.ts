export type MediaType = 'image' | 'video'
export type ReviewStatus = 'pending' | 'verified'
export type UsageRightsStatus = 'known' | 'unknown' | 'restricted'
export type StorageSource = 'google_drive' | 'box'

export const AI_CATEGORIES = [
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

export type AICategory = typeof AI_CATEGORIES[number]

export interface TagSuggestion {
  id: string
  name: string
  source: 'ai' | 'manual' | 'exif'
  confidence?: number
  status: 'suggested' | 'approved' | 'rejected'
  reviewedBy?: string
  reviewedAt?: string
}

export interface MediaItem {
  id: string
  drive_file_id: string
  file_name: string
  drive_url: string
  thumbnail_url: string
  preview_url?: string
  mime_type: string
  media_type: MediaType
  file_size_bytes?: number
  description: string
  species_common?: string
  species_scientific?: string
  location?: string
  capture_date?: string
  photographer?: string
  programme?: string
  keywords: string[]
  ai_suggested_tags: string[]
  verified_tags: string[]
  detailed_tags?: TagSuggestion[]
  review_status: ReviewStatus
  usage_rights_status: UsageRightsStatus
  usage_license?: string
  credit_requirements?: string
  consent_status?: string
  created_at: string
  updated_at: string
  // AI classification & Cloud Storage extensions
  drive_thumbnail_link?: string
  categories?: string[]
  ai_confidence?: number
  detected_objects?: string[]
  visual_elements?: string[]
  ai_description?: string
  storage_source?: StorageSource
  is_favourite?: boolean
}

export interface MediaFilterParams {
  search?: string
  category?: string
  storageSource?: StorageSource | 'all'
  mediaType?: MediaType | 'all'
  species?: string
  location?: string
  dateFrom?: string
  dateTo?: string
  photographer?: string
  programme?: string
  reviewStatus?: ReviewStatus | 'all'
  usageRights?: UsageRightsStatus | 'all'
  sortBy?: 'recently_added' | 'recently_indexed' | 'oldest_first' | 'oldest_capture' | 'most_relevant' | 'highest_confidence' | 'newest_capture' | 'name_asc'
  searchMode?: 'all' | 'visual' | 'natural' | 'keyword' | 'nlp'
  favouriteOnly?: boolean
  page?: number
  pageSize?: number
}
