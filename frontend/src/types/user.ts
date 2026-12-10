export type UserRole = 'admin' | 'reviewer' | 'editor' | 'viewer'

export interface User {
  id: string
  firebase_uid?: string | null
  name: string
  full_name?: string
  email: string
  email_verified?: boolean
  role: UserRole
  title: string
  organisation?: string
  profile_image?: string | null
  avatarInitials: string
  is_active?: boolean
  is_activated?: boolean
  last_login?: string | null
  created_at?: string | null
}

export interface UserPermissions {
  canEditMetadata: boolean
  canReviewTags: boolean
  canVerifyRights?: boolean
  canApproveExternalUse?: boolean
  canAddFacts: boolean
  canApproveFacts: boolean
  canSyncDrive: boolean
  canManageSettings: boolean
  canManageUsers?: boolean
}
