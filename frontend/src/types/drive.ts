export interface DriveSyncStatus {
  connected: boolean
  account_email?: string
  target_folder_name?: string
  target_folder_id?: string
  last_sync_timestamp?: string
  sync_state: 'idle' | 'syncing' | 'success' | 'error'
  files_scanned: number
  new_indexed: number
  updated_indexed: number
  error_message?: string
}

export interface DashboardStats {
  total_media: number
  photographs: number
  videos: number
  pending_reviews: number
  approved_facts: number
  facts_awaiting_approval: number
  outdated_facts: number
  last_sync_timestamp?: string
  // AI Image Classification stats
  total_images?: number
  ai_classified?: number
  unclassified?: number
  categories_detected?: number
}

export interface BoxConnection {
  connected: boolean
  box_email?: string
  connected_email?: string
  connection_status: 'active' | 'disconnected' | 'expired'
  connected_at?: string
  last_synced_at?: string
  last_sync?: string
}

export interface DriveConnection {
  connected: boolean
  connection_id?: string
  google_user_id?: string
  google_email?: string
  connected_email?: string
  profile_picture?: string
  connection_status: 'active' | 'disconnected' | 'expired'
  connected_at?: string
  last_synced_at?: string
  last_sync?: string
  is_cws_shared?: boolean
  configured: boolean
  setup_guide?: string
  app_user_id?: string
  user_name?: string
}

export interface DriveConnectUrlResponse {
  auth_url: string
  state: string
  configured: boolean
  message: string
  setup_guide?: string
}

export interface DriveFileItem {
  id: string
  name: string
  mime_type: string
  is_folder: boolean
  size?: number
  web_view_link?: string
  thumbnail_url?: string
  icon_link?: string
  created_time?: string
  modified_time?: string
  parent_id?: string
  already_imported?: boolean
}

export interface DriveBreadcrumb {
  id: string
  name: string
}

export interface DriveFilesResponse {
  files: DriveFileItem[]
  next_page_token?: string
  current_folder?: DriveBreadcrumb
  breadcrumbs: DriveBreadcrumb[]
  total_count: number
  success: boolean
}

export interface DriveImportRequest {
  file_ids: string[]
  target_folder_id?: string
  share_to_cws?: boolean
  photographer?: string
  location?: string
  programme?: string
}

export interface DriveImportResponse {
  imported_count: number
  skipped_count: number
  total_selected: number
  imported_items: Array<{
    id: string
    drive_file_id: string
    file_name: string
    media_type: string
    is_shared: boolean
  }>
  skipped_items: Array<{
    file_id: string
    reason: string
  }>
  message: string
  success: boolean
}

export interface DriveSyncHistoryItem {
  id: string
  started_at: string
  completed_at?: string
  status: string
  files_scanned: number
  files_added: number
  files_updated: number
  files_skipped: number
  triggered_by?: string
  error_details?: string
}
