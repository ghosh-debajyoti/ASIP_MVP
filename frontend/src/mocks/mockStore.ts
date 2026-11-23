import { MediaItem, MediaFilterParams, TagSuggestion } from '../types/media'
import { FactItem, FactFilterParams } from '../types/facts'
import { ActivityLog, ActivityFilterParams } from '../types/activity'
import { DriveSyncStatus, DashboardStats } from '../types/drive'
import { INITIAL_MOCK_MEDIA } from './mockMedia'
import { INITIAL_MOCK_FACTS } from './mockFacts'
import { INITIAL_MOCK_ACTIVITY } from './mockActivity'

const STORAGE_KEYS = {
  MEDIA: 'cws_find_anything_media_v1',
  FACTS: 'cws_find_anything_facts_v1',
  ACTIVITY: 'cws_find_anything_activity_v1',
  DRIVE_SYNC: 'cws_find_anything_drive_sync_v1',
  MOCK_MODE: 'cws_find_anything_mock_mode_v1',
}

class MockStore {
  private media: MediaItem[] = []
  private facts: FactItem[] = []
  private activity: ActivityLog[] = []
  private driveSync: DriveSyncStatus = {
    connected: true,
    account_email: 'media-archive@cwsindia.org',
    target_folder_name: 'CWS Master Wildlife Archive / Media & Research Repository',
    target_folder_id: '1AbCdEfGhIjKlMnOpQrStUvWxYz',
    last_sync_timestamp: '2024-04-12T18:00:00Z',
    sync_state: 'idle',
    files_scanned: 142,
    new_indexed: 9,
    updated_indexed: 4,
  }
  private mockMode: boolean = true

  constructor() {
    this.init()
  }

  private init() {
    try {
      const storedMedia = localStorage.getItem(STORAGE_KEYS.MEDIA)
      this.media = storedMedia ? JSON.parse(storedMedia) : [...INITIAL_MOCK_MEDIA]

      const storedFacts = localStorage.getItem(STORAGE_KEYS.FACTS)
      this.facts = storedFacts ? JSON.parse(storedFacts) : [...INITIAL_MOCK_FACTS]

      const storedActivity = localStorage.getItem(STORAGE_KEYS.ACTIVITY)
      this.activity = storedActivity ? JSON.parse(storedActivity) : [...INITIAL_MOCK_ACTIVITY]

      const storedDriveSync = localStorage.getItem(STORAGE_KEYS.DRIVE_SYNC)
      if (storedDriveSync) {
        this.driveSync = JSON.parse(storedDriveSync)
      }

      const storedMockMode = localStorage.getItem(STORAGE_KEYS.MOCK_MODE)
      if (storedMockMode !== null) {
        this.mockMode = JSON.parse(storedMockMode)
      }
    } catch {
      this.media = [...INITIAL_MOCK_MEDIA]
      this.facts = [...INITIAL_MOCK_FACTS]
      this.activity = [...INITIAL_MOCK_ACTIVITY]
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
    this.media = [...INITIAL_MOCK_MEDIA]
    this.facts = [...INITIAL_MOCK_FACTS]
    this.activity = [...INITIAL_MOCK_ACTIVITY]
    this.driveSync = {
      connected: true,
      account_email: 'media-archive@cwsindia.org',
      target_folder_name: 'CWS Master Wildlife Archive / Media & Research Repository',
      target_folder_id: '1AbCdEfGhIjKlMnOpQrStUvWxYz',
      last_sync_timestamp: new Date().toISOString(),
      sync_state: 'idle',
      files_scanned: 142,
      new_indexed: 9,
      updated_indexed: 4,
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

  // --- DASHBOARD STATS ---
  public getDashboardStats(): DashboardStats {
    const total_media = this.media.length
    const photographs = this.media.filter(m => m.media_type === 'image').length
    const videos = this.media.filter(m => m.media_type === 'video').length
    const pending_reviews = this.media.filter(m => m.review_status === 'pending').length

    const approved_facts = this.facts.filter(f => f.approval_status === 'approved').length
    const facts_awaiting_approval = this.facts.filter(f => f.approval_status === 'pending').length
    const outdated_facts = this.facts.filter(f => f.approval_status === 'outdated').length

    return {
      total_media,
      photographs,
      videos,
      pending_reviews,
      approved_facts,
      facts_awaiting_approval,
      outdated_facts,
      last_sync_timestamp: this.driveSync.last_sync_timestamp,
    }
  }
}

export const mockStore = new MockStore()
