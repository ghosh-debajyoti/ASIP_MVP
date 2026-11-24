export type FactStatus = 'approved' | 'pending' | 'outdated'
export type FactCategory = 'Programme' | 'Statistics' | 'Conservation' | 'Organisation'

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
