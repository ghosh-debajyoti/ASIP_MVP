export type UserRole = 'admin' | 'reviewer' | 'editor' | 'viewer'

export interface User {
  id: string
  name: string
  full_name?: string
  email: string
  role: UserRole
  title: string
  organisation?: string
  profile_image?: string | null
  avatarInitials: string
  is_active?: boolean
  is_activated?: boolean
}

export interface UserPermissions {
  canEditMetadata: boolean
  canReviewTags: boolean
  canAddFacts: boolean
  canApproveFacts: boolean
  canSyncDrive: boolean
  canManageSettings: boolean
}
