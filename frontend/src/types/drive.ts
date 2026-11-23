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
}
