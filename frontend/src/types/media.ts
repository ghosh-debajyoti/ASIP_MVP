export type MediaType = 'image' | 'video'
export type ReviewStatus = 'pending' | 'verified'
export type UsageRightsStatus = 'known' | 'unknown' | 'restricted'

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
}

export interface MediaFilterParams {
  search?: string
  mediaType?: MediaType | 'all'
  species?: string
  location?: string
  dateFrom?: string
  dateTo?: string
  photographer?: string
  programme?: string
  reviewStatus?: ReviewStatus | 'all'
  usageRights?: UsageRightsStatus | 'all'
  sortBy?: 'newest_capture' | 'oldest_capture' | 'recently_indexed' | 'name_asc'
  page?: number
  pageSize?: number
}
