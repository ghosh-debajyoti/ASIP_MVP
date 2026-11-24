import { MediaItem, MediaFilterParams, TagSuggestion } from '../types/media'
import { FactItem, FactFilterParams } from '../types/facts'
import { ActivityLog, ActivityFilterParams } from '../types/activity'
import {
  DriveSyncStatus,
  DashboardStats,
  DriveConnection,
  DriveConnectUrlResponse,
  DriveFilesResponse,
  DriveFileItem,
  DriveImportRequest,
  DriveImportResponse,
  DriveSyncHistoryItem,
} from '../types/drive'
import { INITIAL_MOCK_MEDIA } from './mockMedia'
import { INITIAL_MOCK_FACTS } from './mockFacts'
import { INITIAL_MOCK_ACTIVITY } from './mockActivity'

const STORAGE_KEYS = {
  MEDIA: 'cws_find_anything_media_v1',
  FACTS: 'cws_find_anything_facts_v1',
  ACTIVITY: 'cws_find_anything_activity_v1',
  DRIVE_SYNC: 'cws_find_anything_drive_sync_v1',
  MOCK_MODE: 'cws_find_anything_mock_mode_v1',
  DRIVE_CONNECTIONS: 'cws_find_anything_drive_connections_v1',
}

class MockStore {
  private media: MediaItem[] = []
  private facts: FactItem[] = []
  private activity: ActivityLog[] = []
  private driveSync: DriveSyncStatus = {
    connected: false,
    account_email: '',
    target_folder_name: '',
    target_folder_id: '',
    last_sync_timestamp: '',
    sync_state: 'idle',
    files_scanned: 0,
    new_indexed: 0,
    updated_indexed: 0,
  }
  private mockMode: boolean = false

  constructor() {
    this.init()
  }

  private init() {
    try {
      // Purge any legacy sample data
      localStorage.removeItem('cws_find_anything_media_v1')
      localStorage.removeItem('cws_find_anything_facts_v1')
      localStorage.removeItem('cws_find_anything_activity_v1')
      localStorage.removeItem('cws_find_anything_drive_sync_v1')
      localStorage.removeItem('cws_find_anything_drive_connections_v1')

      const storedMedia = localStorage.getItem(STORAGE_KEYS.MEDIA)
      this.media = storedMedia ? JSON.parse(storedMedia) : []

      const storedFacts = localStorage.getItem(STORAGE_KEYS.FACTS)
      this.facts = storedFacts ? JSON.parse(storedFacts) : []

      const storedActivity = localStorage.getItem(STORAGE_KEYS.ACTIVITY)
      this.activity = storedActivity ? JSON.parse(storedActivity) : []

      const storedDriveSync = localStorage.getItem(STORAGE_KEYS.DRIVE_SYNC)
      if (storedDriveSync) {
        this.driveSync = JSON.parse(storedDriveSync)
      }

      const storedMockMode = localStorage.getItem(STORAGE_KEYS.MOCK_MODE)
      if (storedMockMode !== null) {
        this.mockMode = JSON.parse(storedMockMode)
      }
    } catch {
      this.media = []
      this.facts = []
      this.activity = []
    }
  }

  private save() {
    try {
      localStorage.setItem(STORAGE_KEYS.MEDIA, JSON.stringify(this.media))
      localStorage.setItem(STORAGE_KEYS.FACTS, JSON.stringify(this.facts))
      localStorage.setItem(STORAGE_KEYS.ACTIVITY, JSON.stringify(this.activity))
      localStorage.setItem(STORAGE_KEYS.DRIVE_SYNC, JSON.stringify(this.driveSync))
      localStorage.setItem(STORAGE_KEYS.MOCK_MODE, JSON.stringify(this.mockMode))
    } catch (e) {
      console.warn('Unable to persist to localStorage', e)
    }
  }

  public resetToDefaults() {
    this.media = []
    this.facts = []
    this.activity = []
    this.driveSync = {
      connected: false,
      account_email: '',
      target_folder_name: '',
      target_folder_id: '',
      last_sync_timestamp: '',
      sync_state: 'idle',
      files_scanned: 0,
      new_indexed: 0,
      updated_indexed: 0,
    }
    this.save()
  }

  public getMockMode(): boolean {
    return this.mockMode
  }

  public setMockMode(enabled: boolean) {
    this.mockMode = enabled
    this.save()
  }

  // --- MEDIA OPERATIONS ---
  public getMedia(params?: MediaFilterParams): { items: MediaItem[]; total: number } {
    let filtered = [...this.media]

    if (params?.search) {
      const q = params.search.toLowerCase().trim()
      filtered = filtered.filter(item => {
        return (
          item.file_name.toLowerCase().includes(q) ||
          item.description.toLowerCase().includes(q) ||
          (item.species_common && item.species_common.toLowerCase().includes(q)) ||
          (item.species_scientific && item.species_scientific.toLowerCase().includes(q)) ||
          (item.location && item.location.toLowerCase().includes(q)) ||
          (item.photographer && item.photographer.toLowerCase().includes(q)) ||
          (item.programme && item.programme.toLowerCase().includes(q)) ||
          item.keywords.some(k => k.toLowerCase().includes(q)) ||
          item.verified_tags.some(t => t.toLowerCase().includes(q)) ||
          item.ai_suggested_tags.some(t => t.toLowerCase().includes(q))
        )
      })
    }

    if (params?.mediaType && params.mediaType !== 'all') {
      filtered = filtered.filter(item => item.media_type === params.mediaType)
    }

    if (params?.species && params.species !== 'all') {
      const sp = params.species.toLowerCase()
      filtered = filtered.filter(item =>
        item.species_common?.toLowerCase().includes(sp) ||
        item.species_scientific?.toLowerCase().includes(sp)
      )
    }

    if (params?.location && params.location !== 'all') {
      const loc = params.location.toLowerCase()
      filtered = filtered.filter(item => item.location?.toLowerCase().includes(loc))
    }

    if (params?.photographer && params.photographer !== 'all') {
      const ph = params.photographer.toLowerCase()
      filtered = filtered.filter(item => item.photographer?.toLowerCase().includes(ph))
    }

    if (params?.programme && params.programme !== 'all') {
      const pr = params.programme.toLowerCase()
      filtered = filtered.filter(item => item.programme?.toLowerCase().includes(pr))
    }

    if (params?.reviewStatus && params.reviewStatus !== 'all') {
      filtered = filtered.filter(item => item.review_status === params.reviewStatus)
    }

    if (params?.usageRights && params.usageRights !== 'all') {
      filtered = filtered.filter(item => item.usage_rights_status === params.usageRights)
    }

    if (params?.category && params.category !== 'all') {
      filtered = filtered.filter(item => item.categories?.includes(params.category!))
    }

    if (params?.storageSource && params.storageSource !== 'all') {
      filtered = filtered.filter(item => item.storage_source === params.storageSource)
    }

    if (params?.favouriteOnly) {
      filtered = filtered.filter(item => Boolean(item.is_favourite))
    }

    if (params?.dateFrom) {
      filtered = filtered.filter(item => !item.capture_date || item.capture_date >= params.dateFrom!)
    }

    if (params?.dateTo) {
      filtered = filtered.filter(item => !item.capture_date || item.capture_date <= params.dateTo!)
    }

    // Sort
    const sortBy = params?.sortBy || 'newest_capture'
    filtered.sort((a, b) => {
      if (sortBy === 'newest_capture') {
        return (b.capture_date || '').localeCompare(a.capture_date || '')
      }
      if (sortBy === 'oldest_capture') {
        return (a.capture_date || '').localeCompare(b.capture_date || '')
      }
      if (sortBy === 'name_asc') {
        return a.file_name.localeCompare(b.file_name)
      }
      if (sortBy === 'recently_indexed') {
        return b.created_at.localeCompare(a.created_at)
      }
      return 0
    })

    const total = filtered.length
    const page = params?.page || 1
    const pageSize = params?.pageSize || 24
    const start = (page - 1) * pageSize
    const paginated = filtered.slice(start, start + pageSize)

    return { items: paginated, total }
  }

  public getMediaById(id: string): MediaItem | undefined {
    return this.media.find(m => m.id === id)
  }

  public updateMediaMetadata(id: string, updates: Partial<MediaItem>, user = 'Current User'): MediaItem | undefined {
    const idx = this.media.findIndex(m => m.id === id)
    if (idx === -1) return undefined

    const updated: MediaItem = {
      ...this.media[idx],
      ...updates,
      updated_at: new Date().toISOString(),
    }
    this.media[idx] = updated

    this.logActivity({
      user_name: user,
      user_role: 'Editor',
      action: 'media_updated',
      action_label: 'Updated media metadata',
      entity_type: 'media',
      entity_id: updated.id,
      entity_title: updated.file_name,
      details: 'Updated descriptive metadata fields & usage rights information.',
    })

    this.save()
    return updated
  }

  public approveMediaTag(mediaId: string, tagId: string, reviewer = 'Current Reviewer'): MediaItem | undefined {
    const item = this.media.find(m => m.id === mediaId)
    if (!item) return undefined

    const detailedTags = item.detailed_tags ? [...item.detailed_tags] : []
    const tagIdx = detailedTags.findIndex(t => t.id === tagId)

    let tagName = ''
    if (tagIdx !== -1) {
      tagName = detailedTags[tagIdx].name
      detailedTags[tagIdx] = {
        ...detailedTags[tagIdx],
        status: 'approved',
        reviewedBy: reviewer,
        reviewedAt: new Date().toISOString(),
      }
    }

    // Add to verified_tags if not already present
    const verified = new Set(item.verified_tags)
    if (tagName) verified.add(tagName)

    // Check if any suggested tags remain pending
    const remainingPending = detailedTags.some(t => t.status === 'suggested')

    item.detailed_tags = detailedTags
    item.verified_tags = Array.from(verified)
    item.review_status = remainingPending ? 'pending' : 'verified'
    item.updated_at = new Date().toISOString()

    this.logActivity({
      user_name: reviewer,
      user_role: 'Reviewer',
      action: 'tag_approved',
      action_label: 'Approved AI suggested tag',
      entity_type: 'ai_review',
      entity_id: item.id,
      entity_title: item.file_name,
      details: `Approved tag "${tagName}". Added to verified searchable metadata.`,
    })

    this.save()
    return item
  }

  public rejectMediaTag(mediaId: string, tagId: string, reviewer = 'Current Reviewer'): MediaItem | undefined {
    const item = this.media.find(m => m.id === mediaId)
    if (!item) return undefined

    const detailedTags = item.detailed_tags ? [...item.detailed_tags] : []
    const tagIdx = detailedTags.findIndex(t => t.id === tagId)

    let tagName = ''
    if (tagIdx !== -1) {
      tagName = detailedTags[tagIdx].name
      detailedTags[tagIdx] = {
        ...detailedTags[tagIdx],
        status: 'rejected',
        reviewedBy: reviewer,
        reviewedAt: new Date().toISOString(),
      }
    }

    // Remove from verified_tags if it was somehow there
    item.verified_tags = item.verified_tags.filter(t => t !== tagName)

    const remainingPending = detailedTags.some(t => t.status === 'suggested')
    item.detailed_tags = detailedTags
    item.review_status = remainingPending ? 'pending' : 'verified'
    item.updated_at = new Date().toISOString()

    this.logActivity({
      user_name: reviewer,
      user_role: 'Reviewer',
      action: 'tag_rejected',
      action_label: 'Rejected AI suggested tag',
      entity_type: 'ai_review',
      entity_id: item.id,
      entity_title: item.file_name,
      details: `Rejected tag "${tagName}". Excluded from verified metadata.`,
    })

    this.save()
    return item
  }

  public addManualMediaTag(mediaId: string, tagName: string, reviewer = 'Current Reviewer'): MediaItem | undefined {
    const item = this.media.find(m => m.id === mediaId)
    if (!item || !tagName.trim()) return undefined

    const cleanTag = tagName.trim()
    const newTag: TagSuggestion = {
      id: `manual-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
      name: cleanTag,
      source: 'manual',
      status: 'approved',
      reviewedBy: reviewer,
      reviewedAt: new Date().toISOString(),
    }

    const detailedTags = item.detailed_tags ? [...item.detailed_tags, newTag] : [newTag]
    const verified = new Set(item.verified_tags)
    verified.add(cleanTag)

    item.detailed_tags = detailedTags
    item.verified_tags = Array.from(verified)
    item.updated_at = new Date().toISOString()

    this.logActivity({
      user_name: reviewer,
      user_role: 'Reviewer',
      action: 'tag_manual_added',
      action_label: 'Added verified tag manually',
      entity_type: 'ai_review',
      entity_id: item.id,
      entity_title: item.file_name,
      details: `Manually added verified tag "${cleanTag}".`,
    })

    this.save()
    return item
  }

  public triggerAITagging(mediaId: string): MediaItem | undefined {
    const item = this.media.find(m => m.id === mediaId)
    if (!item) return undefined

    // Generate simulated Google Cloud Vision labels based on media characteristics
    const candidatePool = [
      { name: 'Fauna', conf: 0.94 },
      { name: 'Wildlife conservation', conf: 0.88 },
      { name: 'Habitat', conf: 0.86 },
      { name: 'Biodiversity', conf: 0.82 },
      { name: 'Natural landscape', conf: 0.79 },
    ]

    const existingNames = new Set(item.detailed_tags?.map(t => t.name.toLowerCase()) || [])
    const newGenerated: TagSuggestion[] = candidatePool
      .filter(c => !existingNames.has(c.name.toLowerCase()))
      .slice(0, 2)
      .map(c => ({
        id: `ai-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
        name: c.name,
        source: 'ai',
        confidence: c.conf,
        status: 'suggested',
      }))

    if (newGenerated.length > 0) {
      item.detailed_tags = [...(item.detailed_tags || []), ...newGenerated]
      item.ai_suggested_tags = [...item.ai_suggested_tags, ...newGenerated.map(t => t.name)]
      item.review_status = 'pending'
      item.updated_at = new Date().toISOString()

      this.logActivity({
        user_name: 'Current User',
        user_role: 'Editor',
        action: 'ai_tagging_triggered',
        action_label: 'Triggered AI image label detection',
        entity_type: 'media',
        entity_id: item.id,
        entity_title: item.file_name,
        details: `Received ${newGenerated.length} new AI label suggestions awaiting human verification.`,
      })

      this.save()
    }

    return item
  }

  // --- FACTS OPERATIONS ---
  public getFacts(params?: FactFilterParams): { items: FactItem[]; total: number } {
    let filtered = [...this.facts]

    if (params?.search) {
      const q = params.search.toLowerCase().trim()
      filtered = filtered.filter(f =>
        f.title.toLowerCase().includes(q) ||
        f.fact_value.toLowerCase().includes(q) ||
        f.description.toLowerCase().includes(q) ||
        f.reporting_period.toLowerCase().includes(q) ||
        f.source_document_name.toLowerCase().includes(q)
      )
    }

    if (params?.category && params.category !== 'all') {
      filtered = filtered.filter(f => f.category === params.category)
    }

    if (params?.approvalStatus && params.approvalStatus !== 'all') {
      filtered = filtered.filter(f => f.approval_status === params.approvalStatus)
    }

    if (params?.reportingPeriod) {
      const rp = params.reportingPeriod.toLowerCase()
      filtered = filtered.filter(f => f.reporting_period.toLowerCase().includes(rp))
    }

    // Sort
    const sortBy = params?.sortBy || 'recently_updated'
    filtered.sort((a, b) => {
      if (sortBy === 'recently_updated') {
        return b.updated_at.localeCompare(a.updated_at)
      }
      if (sortBy === 'title_asc') {
        return a.title.localeCompare(b.title)
      }
      if (sortBy === 'period_desc') {
        return b.reporting_period.localeCompare(a.reporting_period)
      }
      return 0
    })

    const total = filtered.length
    const page = params?.page || 1
    const pageSize = params?.pageSize || 20
    const start = (page - 1) * pageSize
    const paginated = filtered.slice(start, start + pageSize)

    return { items: paginated, total }
  }

  public getFactById(id: string): FactItem | undefined {
    return this.facts.find(f => f.id === id)
  }

  public createFact(data: Omit<FactItem, 'id' | 'approval_status' | 'created_at' | 'updated_at'>, user = 'Current Editor'): FactItem {
    const newFact: FactItem = {
      ...data,
      id: `fact-${Date.now()}`,
      approval_status: 'pending', // strict rule: new facts always start as Pending
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    }

    this.facts.unshift(newFact)

    this.logActivity({
      user_name: user,
      user_role: 'Editor',
      action: 'fact_created',
      action_label: 'Created pending institutional fact',
      entity_type: 'fact',
      entity_id: newFact.id,
      entity_title: newFact.title,
      details: `Submitted for review with reporting period "${newFact.reporting_period}". Source: "${newFact.source_document_name}".`,
    })

    this.save()
    return newFact
  }

  public updateFact(id: string, updates: Partial<FactItem>, user = 'Current Editor'): FactItem | undefined {
    const idx = this.facts.findIndex(f => f.id === id)
    if (idx === -1) return undefined

    const updated: FactItem = {
      ...this.facts[idx],
      ...updates,
      updated_at: new Date().toISOString(),
    }
    this.facts[idx] = updated

    this.logActivity({
      user_name: user,
      user_role: 'Editor',
      action: 'fact_updated',
      action_label: 'Updated fact information',
      entity_type: 'fact',
      entity_id: updated.id,
      entity_title: updated.title,
      details: 'Updated fact values or source references.',
    })

    this.save()
    return updated
  }

  public approveFact(id: string, reviewer = 'Current Reviewer'): FactItem | undefined {
    const idx = this.facts.findIndex(f => f.id === id)
    if (idx === -1) return undefined

    const now = new Date().toISOString()
    const updated: FactItem = {
      ...this.facts[idx],
      approval_status: 'approved',
      approved_by: reviewer,
      approved_at: now,
      last_reviewed_at: now,
      updated_at: now,
    }
    this.facts[idx] = updated

    this.logActivity({
      user_name: reviewer,
      user_role: 'Reviewer',
      action: 'fact_approved',
      action_label: 'Approved institutional fact',
      entity_type: 'fact',
      entity_id: updated.id,
      entity_title: updated.title,
      details: `Sign-off granted. Source document verified: "${updated.source_document_name}".`,
    })

    this.save()
    return updated
  }

  public markFactOutdated(id: string, reviewer = 'Current Reviewer'): FactItem | undefined {
    const idx = this.facts.findIndex(f => f.id === id)
    if (idx === -1) return undefined

    const now = new Date().toISOString()
    const updated: FactItem = {
      ...this.facts[idx],
      approval_status: 'outdated',
      last_reviewed_at: now,
      updated_at: now,
    }
    this.facts[idx] = updated

    this.logActivity({
      user_name: reviewer,
      user_role: 'Reviewer',
      action: 'fact_marked_outdated',
      action_label: 'Marked fact as outdated',
      entity_type: 'fact',
      entity_id: updated.id,
      entity_title: updated.title,
      details: 'Information flagged as historical or superseded by newer reporting period.',
    })

    this.save()
    return updated
  }

  // --- ACTIVITY LOGS ---
  public getActivity(params?: ActivityFilterParams): { items: ActivityLog[]; total: number } {
    let filtered = [...this.activity]

    if (params?.search) {
      const q = params.search.toLowerCase()
      filtered = filtered.filter(a =>
        a.user_name.toLowerCase().includes(q) ||
        a.action_label.toLowerCase().includes(q) ||
        a.entity_title.toLowerCase().includes(q) ||
        (a.details && a.details.toLowerCase().includes(q))
      )
    }

    if (params?.entityType && params.entityType !== 'all') {
      filtered = filtered.filter(a => a.entity_type === params.entityType)
    }

    if (params?.action && params.action !== 'all') {
      filtered = filtered.filter(a => a.action === params.action)
    }

    filtered.sort((a, b) => b.timestamp.localeCompare(a.timestamp))
    return { items: filtered, total: filtered.length }
  }

  private logActivity(entry: Omit<ActivityLog, 'id' | 'timestamp'>) {
    const log: ActivityLog = {
      ...entry,
      id: `act-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
      timestamp: new Date().toISOString(),
    }
    this.activity.unshift(log)
    if (this.activity.length > 200) {
      this.activity.pop()
    }
  }

  // --- DRIVE SYNC ---
  public getDriveSyncStatus(): DriveSyncStatus {
    return { ...this.driveSync }
  }

  public triggerDriveSync(): Promise<DriveSyncStatus> {
    this.driveSync.sync_state = 'syncing'
    this.save()

    return new Promise(resolve => {
      setTimeout(() => {
        const now = new Date().toISOString()
        this.driveSync = {
          ...this.driveSync,
          sync_state: 'success',
          last_sync_timestamp: now,
          files_scanned: 148,
          new_indexed: 0,
          updated_indexed: 1,
        }

        this.logActivity({
          user_name: 'Current User',
          user_role: 'Admin',
          action: 'drive_synced',
          action_label: 'Manual Drive synchronisation completed',
          entity_type: 'drive',
          entity_id: 'sync-manual',
          entity_title: 'Google Drive Media Archive Sync',
          details: 'Scanned CWS Master Archive. Verified 148 files in Google Drive. Zero missing references.',
        })

        this.save()
        resolve(this.driveSync)
      }, 1200)
    })
  }

  // --- MULTI-USER GOOGLE DRIVE OPERATIONS ---
  private getCurrentUserRole(): string {
    return localStorage.getItem('cws_current_role') || 'admin'
  }

  public getCurrentUserDriveConnection(): DriveConnection {
    const role = this.getCurrentUserRole()
    try {
      const stored = localStorage.getItem('cws_multiuser_drive_connections')
      if (stored) {
        const parsed = JSON.parse(stored)
        if (parsed[role]) {
          return parsed[role]
        }
      }
    } catch {
      // ignore
    }

    // Check explicit active connection from localStorage
    const isExplicitlyConnected = localStorage.getItem(`cws_drive_connected_${role}`) === 'true'
    if (isExplicitlyConnected) {
      const email = localStorage.getItem(`cws_drive_email_${role}`) || 'debajyoti0607@gmail.com'
      return {
        connected: true,
        connection_id: `conn-${role}-active`,
        google_user_id: `g-usr-${role}`,
        google_email: email,
        profile_picture: null,
        connection_status: 'active',
        connected_at: new Date().toISOString(),
        last_synced_at: new Date().toISOString(),
        is_cws_shared: true,
        configured: true,
        app_user_id: `usr-${role}`,
        user_name: 'Debajyoti Ghosh',
      }
    }

    return {
      connected: false,
      connection_status: 'disconnected',
      configured: true,
      app_user_id: `usr-${role}`,
      user_name: role.toUpperCase(),
    }
  }

  public connectCurrentUserDrive(customEmail?: string): DriveConnection {
    const role = this.getCurrentUserRole()
    const email = customEmail || 'debajyoti0607@gmail.com'
    localStorage.setItem(`cws_drive_connected_${role}`, 'true')
    localStorage.setItem(`cws_drive_email_${role}`, email)
    this.driveSync.connected = true
    this.driveSync.account_email = email
    this.save()

    const connection: DriveConnection = {
      connected: true,
      connection_id: `conn-${role}-${Date.now()}`,
      google_user_id: `g-usr-${role}`,
      google_email: email,
      profile_picture: null,
      connection_status: 'active',
      connected_at: new Date().toISOString(),
      last_synced_at: new Date().toISOString(),
      is_cws_shared: true,
      configured: true,
      app_user_id: `usr-${role}`,
      user_name: 'Debajyoti Ghosh',
    }

    try {
      const stored = localStorage.getItem('cws_multiuser_drive_connections')
      const parsed = stored ? JSON.parse(stored) : {}
      parsed[role] = connection
      localStorage.setItem('cws_multiuser_drive_connections', JSON.stringify(parsed))
    } catch {
      // ignore
    }

    return connection
  }

  public disconnectCurrentUserDrive(): { success: boolean; message: string } {
    const role = this.getCurrentUserRole()
    localStorage.removeItem(`cws_drive_connected_${role}`)
    localStorage.removeItem(`cws_drive_email_${role}`)
    this.driveSync.connected = false
    this.driveSync.account_email = ''
    this.save()

    try {
      const stored = localStorage.getItem('cws_multiuser_drive_connections')
      const parsed = stored ? JSON.parse(stored) : {}
      if (parsed[role]) {
        parsed[role].connected = false
        parsed[role].connection_status = 'disconnected'
        localStorage.setItem('cws_multiuser_drive_connections', JSON.stringify(parsed))
      }
    } catch {
      // ignore
    }

    return {
      success: true,
      message: 'Google Drive disconnected cleanly. Original Google Drive files were not affected.',
    }
  }

  public getCurrentUserBoxConnection(): { connected: boolean; box_email?: string; connection_status: string; last_synced_at?: string } {
    const role = this.getCurrentUserRole()
    const isBoxConnected = localStorage.getItem(`cws_box_connected_${role}`) === 'true'
    if (isBoxConnected) {
      const email = localStorage.getItem(`cws_box_email_${role}`) || 'debajyoti.box@cwsindia.org'
      return {
        connected: true,
        box_email: email,
        connection_status: 'active',
        last_synced_at: new Date().toISOString(),
      }
    }
    return {
      connected: false,
      connection_status: 'disconnected',
    }
  }

  public connectCurrentUserBox(customEmail?: string) {
    const role = this.getCurrentUserRole()
    const email = customEmail || 'debajyoti.box@cwsindia.org'
    localStorage.setItem(`cws_box_connected_${role}`, 'true')
    localStorage.setItem(`cws_box_email_${role}`, email)
    return { connected: true, box_email: email, connection_status: 'active', last_synced_at: new Date().toISOString() }
  }

  public disconnectCurrentUserBox(): { success: boolean; message: string } {
    const role = this.getCurrentUserRole()
    localStorage.removeItem(`cws_box_connected_${role}`)
    localStorage.removeItem(`cws_box_email_${role}`)
    return { success: true, message: 'Box account disconnected.' }
  }

  public getMockConnectUrl(): DriveConnectUrlResponse {
    return {
      auth_url: '/drive?connected=true&mock=true',
      state: 'mock_state_token',
      configured: true,
      message: 'Simulated multi-user Google OAuth connection flow.',
    }
  }

  public listMockDriveFiles(params?: {
    folder_id?: string
    search?: string
    mime_filter?: string
  }): DriveFilesResponse {
    const role = this.getCurrentUserRole()
    const folderId = params?.folder_id || 'root'
    const search = params?.search?.toLowerCase() || ''
    const filter = params?.mime_filter?.toLowerCase() || ''

    // Role-specific mock library
    let folders: Array<{ id: string; name: string; parent_id: string }> = []
    let files: DriveFileItem[] = []

    if (role === 'reviewer') {
      folders = [
        { id: 'fld_rev_01', name: 'Wayanad Forest Division Surveys', parent_id: 'root' },
        { id: 'fld_rev_02', name: 'Species Identification Submissions', parent_id: 'root' },
        { id: 'fld_rev_sub_01', name: 'Canopy Camera Trap Batch A', parent_id: 'fld_rev_01' },
      ]
      files = [
        {
          id: 'gdrive_rev_001',
          name: 'WAYANAD_ELEPHANT_CORRIDOR_SURVEY_2024.jpg',
          mime_type: 'image/jpeg',
          is_folder: false,
          size: 5120000,
          created_time: '2024-02-10T09:30:00Z',
          modified_time: '2024-02-10T11:20:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_rev_001/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80',
          parent_id: 'root',
        },
        {
          id: 'gdrive_rev_002',
          name: 'WAYANAD_ANNUAL_WILDLIFE_CENSUS_REPORT.pdf',
          mime_type: 'application/pdf',
          is_folder: false,
          size: 2400000,
          created_time: '2024-01-15T08:00:00Z',
          modified_time: '2024-01-15T08:00:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_rev_002/view',
          parent_id: 'root',
        },
        {
          id: 'gdrive_rev_003',
          name: 'DHOLE_PACK_WAYANAD_BORDER_TRAIL.mp4',
          mime_type: 'video/mp4',
          is_folder: false,
          size: 38400000,
          created_time: '2024-02-18T14:10:00Z',
          modified_time: '2024-02-18T14:10:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_rev_003/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1544979590-37e9b47eb705?auto=format&fit=crop&w=800&q=80',
          parent_id: 'fld_rev_01',
        },
        {
          id: 'gdrive_rev_004',
          name: 'MALABAR_GIANT_SQUIRREL_FEEDING.jpg',
          mime_type: 'image/jpeg',
          is_folder: false,
          size: 4200000,
          created_time: '2024-03-01T10:15:00Z',
          modified_time: '2024-03-01T10:15:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_rev_004/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1549608276-5786777e6587?auto=format&fit=crop&w=800&q=80',
          parent_id: 'fld_rev_sub_01',
        },
      ]
    } else if (role === 'editor') {
      folders = [
        { id: 'fld_ed_01', name: 'Community Workshop Outreach 2024', parent_id: 'root' },
        { id: 'fld_ed_02', name: 'Press & Publication Media Kits', parent_id: 'root' },
      ]
      files = [
        {
          id: 'gdrive_ed_001',
          name: 'WILD_SEVE_FARMER_INTERACTION_GUNDLUPET.jpg',
          mime_type: 'image/jpeg',
          is_folder: false,
          size: 3950000,
          created_time: '2024-02-25T11:00:00Z',
          modified_time: '2024-02-25T11:00:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_ed_001/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=800&q=80',
          parent_id: 'root',
        },
        {
          id: 'gdrive_ed_002',
          name: 'CWS_ANNUAL_REPORT_INFOGRAPHICS.pdf',
          mime_type: 'application/pdf',
          is_folder: false,
          size: 5200000,
          created_time: '2024-01-30T16:20:00Z',
          modified_time: '2024-01-30T16:20:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_ed_002/view',
          parent_id: 'root',
        },
        {
          id: 'gdrive_ed_003',
          name: 'COMMUNITY_LIVELIHOODS_AUDIO_CLIPS.mp4',
          mime_type: 'video/mp4',
          is_folder: false,
          size: 61200000,
          created_time: '2024-03-05T13:40:00Z',
          modified_time: '2024-03-05T13:40:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_ed_003/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1540573133985-87b6da6d54a9?auto=format&fit=crop&w=800&q=80',
          parent_id: 'fld_ed_01',
        },
      ]
    } else {
      // Admin / Default
      folders = [
        { id: 'fld_adm_01', name: 'Bandipur Tiger Camera Traps 2024', parent_id: 'root' },
        { id: 'fld_adm_02', name: 'Western Ghats Long-Term Research', parent_id: 'root' },
        { id: 'fld_adm_sub_01', name: 'Block 4 Night Transects', parent_id: 'fld_adm_01' },
      ]
      files = [
        {
          id: 'gdrive_adm_001',
          name: 'CWS_BANDIPUR_MALE_TIGER_TRAIL_01.jpg',
          mime_type: 'image/jpeg',
          is_folder: false,
          size: 4821000,
          created_time: '2024-01-10T14:20:00Z',
          modified_time: '2024-01-10T14:20:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_adm_001/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1561731216-c3a4d99437d5?auto=format&fit=crop&w=800&q=80',
          parent_id: 'root',
        },
        {
          id: 'gdrive_adm_002',
          name: 'KABINI_LEOPARD_RESTING_TREE.jpg',
          mime_type: 'image/jpeg',
          is_folder: false,
          size: 6540000,
          created_time: '2024-02-11T08:15:00Z',
          modified_time: '2024-02-11T08:15:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_adm_002/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1456926631375-92c8ce872def?auto=format&fit=crop&w=800&q=80',
          parent_id: 'root',
        },
        {
          id: 'gdrive_adm_003',
          name: 'WESTERN_GHATS_ECOSYSTEM_HEALTH_REPORT_2024.pdf',
          mime_type: 'application/pdf',
          is_folder: false,
          size: 8900000,
          created_time: '2024-03-01T10:00:00Z',
          modified_time: '2024-03-01T10:00:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_adm_003/view',
          parent_id: 'root',
        },
        {
          id: 'gdrive_adm_004',
          name: 'ELEPHANT_HERD_CROSSING_KABINI_SUMMER.mp4',
          mime_type: 'video/mp4',
          is_folder: false,
          size: 84300000,
          created_time: '2024-03-13T12:30:00Z',
          modified_time: '2024-03-13T12:30:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_adm_004/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80',
          parent_id: 'fld_adm_01',
        },
        {
          id: 'gdrive_adm_005',
          name: 'NIGHT_CAMERA_TRAP_SLOTH_BEAR.jpg',
          mime_type: 'image/jpeg',
          is_folder: false,
          size: 3670000,
          created_time: '2024-03-14T22:15:00Z',
          modified_time: '2024-03-14T22:15:00Z',
          web_view_link: 'https://drive.google.com/file/d/gdrive_adm_005/view',
          thumbnail_url: 'https://images.unsplash.com/photo-1589656966895-2f33e7653819?auto=format&fit=crop&w=800&q=80',
          parent_id: 'fld_adm_sub_01',
        },
      ]
    }

    // Mark already imported files
    const existingFileIds = new Set(this.media.map(m => m.drive_file_id))
    files = files.map(f => ({
      ...f,
      already_imported: existingFileIds.has(f.id),
    }))

    // Filter by search or current folder
    let displayedFolders = folders
      .filter(f => f.parent_id === folderId)
      .map(f => ({
        id: f.id,
        name: f.name,
        mime_type: 'application/vnd.google-apps.folder',
        is_folder: true,
        parent_id: f.parent_id,
      }))

    let displayedFiles = files.filter(f => {
      if (search) {
        return f.name.toLowerCase().includes(search)
      }
      return f.parent_id === folderId
    })

    if (filter) {
      displayedFiles = displayedFiles.filter(f => {
        if (filter === 'image') return f.mime_type.startsWith('image/')
        if (filter === 'video') return f.mime_type.startsWith('video/')
        if (filter === 'pdf') return f.mime_type === 'application/pdf'
        if (filter === 'document') return f.mime_type.includes('pdf') || f.mime_type.includes('document')
        return true
      })
    }

    if (search) {
      displayedFolders = [] // direct search reveals files
    }

    // Calculate breadcrumbs
    const breadcrumbs = [{ id: 'root', name: 'My Google Drive' }]
    let curr = folderId
    const chain = []
    while (curr && curr !== 'root') {
      const fObj = folders.find(f => f.id === curr)
      if (fObj) {
        chain.unshift({ id: fObj.id, name: fObj.name })
        curr = fObj.parent_id
      } else {
        break
      }
    }
    breadcrumbs.push(...chain)

    const currentFolder =
      folderId === 'root'
        ? { id: 'root', name: 'My Google Drive' }
        : folders.find(f => f.id === folderId) || { id: folderId, name: folderId }

    const combined: DriveFileItem[] = [...displayedFolders, ...displayedFiles]

    return {
      files: combined,
      next_page_token: undefined,
      current_folder: currentFolder,
      breadcrumbs,
      total_count: combined.length,
      success: true,
    }
  }

  public importMockDriveFiles(data: DriveImportRequest): DriveImportResponse {
    const role = this.getCurrentUserRole()
    const { files } = this.listMockDriveFiles()
    const existingFileIds = new Set(this.media.map(m => m.drive_file_id))

    const imported_items: any[] = []
    const skipped_items: any[] = []

    for (const fid of data.file_ids) {
      if (existingFileIds.has(fid)) {
        skipped_items.push({ file_id: fid, reason: 'Already in archive' })
        continue
      }
      const fileMeta = files.find(f => f.id === fid)
      if (!fileMeta || fileMeta.is_folder) {
        skipped_items.push({ file_id: fid, reason: 'Not an importable media file' })
        continue
      }

      const isVideo = fileMeta.mime_type.startsWith('video/')
      const newMedia: MediaItem = {
        id: `med-imp-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
        drive_file_id: fid,
        file_name: fileMeta.name,
        mime_type: fileMeta.mime_type,
        media_type: isVideo ? 'video' : 'image',
        drive_url: fileMeta.web_view_link || `https://drive.google.com/file/d/${fid}/view`,
        thumbnail_url: fileMeta.thumbnail_url || 'https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80',
        file_size_bytes: fileMeta.size || 4000000,
        description: `Imported from Google Drive: ${fileMeta.name}`,
        species_common: fileMeta.name.includes('TIGER') ? 'Tiger' : fileMeta.name.includes('ELEPHANT') ? 'Asian Elephant' : undefined,
        location: data.location || 'Western Ghats, India',
        capture_date: '2024-03-01',
        photographer: data.photographer || 'CWS Field Staff',
        programme: data.programme || 'Species Monitoring',
        keywords: ['Google Drive Import', 'Wildlife'],
        usage_rights_status: 'known',
        review_status: 'pending',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        ai_suggested_tags: ['Fauna', 'Wildlife'],
        verified_tags: [],
        detailed_tags: [],
      }

      this.media.unshift(newMedia)
      imported_items.push({
        id: newMedia.id,
        drive_file_id: fid,
        file_name: fileMeta.name,
        media_type: newMedia.media_type,
        is_shared: !!data.share_to_cws,
      })
    }

    this.save()

    this.logActivity({
      user_name: role.toUpperCase(),
      user_role: role.charAt(0).toUpperCase() + role.slice(1),
      action: 'drive_imported',
      action_label: 'Imported Files to Archive',
      entity_type: 'media',
      entity_id: 'imp-mock',
      entity_title: `${imported_items.length} files from Drive`,
      details: `Imported ${imported_items.length} files from Google Drive to CWS Smart Archive.`,
    })

    return {
      imported_count: imported_items.length,
      skipped_count: skipped_items.length,
      total_selected: data.file_ids.length,
      imported_items,
      skipped_items,
      message: `Successfully added ${imported_items.length} files to archive (${skipped_items.length} skipped duplicates).`,
      success: true,
    }
  }

  public getDriveSyncHistory(): { success: boolean; items: DriveSyncHistoryItem[] } {
    return {
      success: true,
      items: [
        {
          id: 'log-001',
          started_at: '2024-04-12T17:58:00Z',
          completed_at: '2024-04-12T18:00:00Z',
          status: 'success',
          files_scanned: 148,
          files_added: 4,
          files_updated: 2,
          files_skipped: 1,
          triggered_by: 'Dr. Krithi K. Karanth',
        },
      ],
    }
  }

  // --- DASHBOARD STATS ---
  public getDashboardStats(): DashboardStats {
    const total_media = this.media.length
    const photographs = this.media.filter(m => m.media_type === 'image').length
    const videos = this.media.filter(m => m.media_type === 'video').length
    const pending_reviews = this.media.filter(m => m.review_status === 'pending').length

    const approved_facts = this.facts.filter(f => f.approval_status === 'approved').length
    const facts_awaiting_approval = this.facts.filter(f => f.approval_status === 'pending').length
    const outdated_facts = this.facts.filter(f => f.approval_status === 'outdated').length

    const total_images = photographs
    const ai_classified = this.media.filter(m => (m.categories && m.categories.length > 0) || (m.verified_tags && m.verified_tags.length > 0)).length
    const unclassified = Math.max(0, total_images - ai_classified)

    const uniqueCategories = new Set<string>()
    this.media.forEach(m => {
      m.categories?.forEach(c => uniqueCategories.add(c))
    })

    return {
      total_media,
      photographs,
      videos,
      pending_reviews,
      approved_facts,
      facts_awaiting_approval,
      outdated_facts,
      last_sync_timestamp: this.driveSync.last_sync_timestamp,
      total_images,
      ai_classified,
      unclassified,
      categories_detected: uniqueCategories.size,
    }
  }
}

export const mockStore = new MockStore()
