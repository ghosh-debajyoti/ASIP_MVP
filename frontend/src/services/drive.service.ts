import { apiClient } from './api'
import {
  CloudVisionStatus,
  DriveFileItem,
  DriveFilesResponse,
  DriveImportRequest,
  DriveImportResponse,
  DriveIntegrationStatus,
  DrivePublicFolderIndexResponse,
  DriveSyncJobStatus,
} from '../types/drive'
import { MediaItem } from '../types/media'

function normalizeDriveFile(raw: any): DriveFileItem {
  return {
    id: raw.id,
    name: raw.name,
    mime_type: raw.mimeType ?? raw.mime_type ?? '',
    is_folder: Boolean(raw.is_folder),
    size: raw.size ?? undefined,
    web_view_link: raw.webViewLink ?? raw.web_view_link ?? undefined,
    thumbnail_url: raw.thumbnailLink ?? raw.thumbnail_url ?? undefined,
    icon_link: raw.iconLink ?? raw.icon_link ?? undefined,
    created_time: raw.createdTime ?? raw.created_time ?? undefined,
    modified_time: raw.modifiedTime ?? raw.modified_time ?? undefined,
    parent_id: raw.parent_id ?? undefined,
    already_imported: Boolean(raw.already_imported),
  }
}

export const driveService = {
  getIntegrationStatus: (): Promise<DriveIntegrationStatus> => {
    return apiClient<DriveIntegrationStatus>('/drive/status')
  },

  listPublicFolder: async (
    folderId: string,
    params: {
      search?: string
      mimeFilter?: string
      pageSize?: number
      pageToken?: string
    } = {}
  ): Promise<DriveFilesResponse> => {
    const query = new URLSearchParams()
    if (params.search) query.set('search', params.search)
    if (params.mimeFilter) query.set('mime_filter', params.mimeFilter)
    if (params.pageSize) query.set('page_size', String(params.pageSize))
    if (params.pageToken) query.set('page_token', params.pageToken)

    const qs = query.toString()
    const endpoint = `/drive/public/folders/${encodeURIComponent(folderId.trim())}${qs ? `?${qs}` : ''}`
    const res = await apiClient<any>(endpoint)
    return {
      files: Array.isArray(res.files) ? res.files.map(normalizeDriveFile) : [],
      next_page_token: res.next_page_token ?? undefined,
      current_folder: res.current_folder ?? undefined,
      breadcrumbs: Array.isArray(res.breadcrumbs) ? res.breadcrumbs : [],
      total_count: res.total_count ?? 0,
      success: Boolean(res.success),
    }
  },

  importPublicFiles: (payload: DriveImportRequest): Promise<DriveImportResponse> => {
    return apiClient<DriveImportResponse>('/drive/public/import', {
      method: 'POST',
      body: JSON.stringify({
        file_ids: payload.file_ids,
        share_to_cws: Boolean(payload.share_to_cws),
        photographer: payload.photographer,
        location: payload.location,
        programme: payload.programme,
        run_cloud_vision: Boolean(payload.run_cloud_vision),
      }),
    })
  },

  indexPublicFolder: (
    folderId: string,
    options: { shareToCws?: boolean; runCloudVision?: boolean } = {}
  ): Promise<DrivePublicFolderIndexResponse> => {
    return apiClient<DrivePublicFolderIndexResponse>(
      `/drive/public/folders/${encodeURIComponent(folderId.trim())}/index`,
      {
        method: 'POST',
        body: JSON.stringify({
          share_to_cws: options.shareToCws ?? true,
          run_cloud_vision: options.runCloudVision ?? true,
        }),
      }
    )
  },

  getPublicSyncJobStatus: (jobId: string): Promise<DriveSyncJobStatus> => {
    return apiClient<DriveSyncJobStatus>(`/drive/public/sync-jobs/${encodeURIComponent(jobId)}`)
  },

  getCloudVisionStatus: (): Promise<CloudVisionStatus> => {
    return apiClient<CloudVisionStatus>('/ai/cloud-vision/status')
  },

  analyzeMediaWithCloudVision: (
    mediaId: string,
    options: { background?: boolean; force?: boolean } = {}
  ): Promise<MediaItem | { queued: boolean; media_id: string; status: string; message: string }> => {
    const query = new URLSearchParams()
    if (options.background) query.set('background', 'true')
    if (options.force) query.set('force', 'true')
    const qs = query.toString()
    return apiClient(`/ai/cloud-vision/analyze/${encodeURIComponent(mediaId)}${qs ? `?${qs}` : ''}`, {
      method: 'POST',
    })
  },
}
