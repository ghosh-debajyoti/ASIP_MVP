export type ActivityAction =
  | 'media_updated'
  | 'tag_approved'
  | 'tag_rejected'
  | 'tag_manual_added'
  | 'tags_reviewed'
  | 'fact_created'
  | 'fact_updated'
  | 'fact_approved'
  | 'fact_marked_outdated'
  | 'drive_synced'
  | 'drive_connected'
  | 'drive_disconnected'
  | 'drive_imported'
  | 'ai_tagging_triggered'

export interface ActivityLog {
  id: string
  user_name: string
  user_role: string
  action: ActivityAction
  action_label: string
  entity_type: 'media' | 'fact' | 'ai_review' | 'drive' | 'drive_connection'
  entity_id: string
  entity_title: string
  timestamp: string
  details?: string
}

export interface ActivityFilterParams {
  search?: string
  entityType?: 'all' | 'media' | 'fact' | 'ai_review' | 'drive'
  action?: string
  dateFrom?: string
  dateTo?: string
  pageSize?: number
}
