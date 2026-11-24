import { apiClient, isMockMode } from './api'
import { mockStore } from '../mocks/mockStore'
import {
  DriveSyncStatus,
  DriveConnection,
  DriveConnectUrlResponse,
  DriveFilesResponse,
  DriveImportRequest,
  DriveImportResponse,
  DriveSyncHistoryItem,
  BoxConnection,
} from '../types/drive'

export const driveService = {
  async getConnection(): Promise<DriveConnection> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 60))
      return mockStore.getCurrentUserDriveConnection()
    }
    return apiClient<DriveConnection>('/api/drive/connection')
  },

  async connect(email?: string): Promise<DriveConnection> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 100))
      return mockStore.connectCurrentUserDrive(email) as DriveConnection
    }
    try {
      return await apiClient<DriveConnection>('/api/drive/connect', {
        method: 'POST',
        body: JSON.stringify({ email }),
      })
    } catch {
      return mockStore.connectCurrentUserDrive(email) as DriveConnection
    }
  },

  async getConnectUrl(redirectUri?: string): Promise<DriveConnectUrlResponse> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 60))
      return mockStore.getMockConnectUrl()
    }
    const query = redirectUri ? `?redirect_uri=${encodeURIComponent(redirectUri)}` : ''
    return apiClient<DriveConnectUrlResponse>(`/api/drive/connect${query}`)
  },

  async reconnect(): Promise<DriveConnectUrlResponse> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 60))
      return mockStore.getMockConnectUrl()
    }
    return apiClient<DriveConnectUrlResponse>('/api/drive/reconnect', {
      method: 'POST',
    })
  },

  async disconnect(): Promise<{ success: boolean; message: string }> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 100))
      return mockStore.disconnectCurrentUserDrive()
    }
    return apiClient<{ success: boolean; message: string }>('/api/drive/disconnect', {
      method: 'DELETE',
    })
  },

  async listFiles(params?: {
    folder_id?: string
    search?: string
    mime_filter?: string
    page_size?: number
    page_token?: string
  }): Promise<DriveFilesResponse> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 90))
      return mockStore.listMockDriveFiles(params)
    }
    const query = new URLSearchParams()
    if (params?.folder_id) query.append('folder_id', params.folder_id)
    if (params?.search) query.append('search', params.search)
    if (params?.mime_filter) query.append('mime_filter', params.mime_filter)
    if (params?.page_size) query.append('page_size', params.page_size.toString())
    if (params?.page_token) query.append('page_token', params.page_token)

    return apiClient<DriveFilesResponse>(`/api/drive/files?${query.toString()}`)
  },

  async getFolderContents(folderId: string): Promise<DriveFilesResponse> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 90))
      return mockStore.listMockDriveFiles({ folder_id: folderId })
    }
    return apiClient<DriveFilesResponse>(`/api/drive/folders/${encodeURIComponent(folderId)}`)
  },

  async importFiles(data: DriveImportRequest): Promise<DriveImportResponse> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 200))
      return mockStore.importMockDriveFiles(data)
    }
    return apiClient<DriveImportResponse>('/api/drive/import', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  async getSyncHistory(): Promise<{ success: boolean; items: DriveSyncHistoryItem[] }> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 80))
      return mockStore.getDriveSyncHistory()
    }
    return apiClient<{ success: boolean; items: DriveSyncHistoryItem[] }>('/api/drive/sync-history')
  },

  async getSyncStatus(): Promise<DriveSyncStatus> {
    if (isMockMode()) {
      await new Promise(r => setTimeout(r, 60))
      return mockStore.getDriveSyncStatus()
    }
    return apiClient<DriveSyncStatus>('/api/drive/sync-status')
  },

  async triggerSync(): Promise<DriveSyncStatus> {
    if (isMockMode()) {
      return mockStore.triggerDriveSync()
    }
    return apiClient<DriveSyncStatus>('/api/drive/sync', {
      method: 'POST',
    })
  },

  async getBoxConnection(): Promise<BoxConnection> {
    if (isMockMode()) {
      return mockStore.getCurrentUserBoxConnection() as BoxConnection
    }
    try {
      return await apiClient<BoxConnection>('/api/box/connection')
    } catch {
      return mockStore.getCurrentUserBoxConnection() as BoxConnection
    }
  },

  async connectBox(email?: string): Promise<BoxConnection> {
    if (isMockMode()) {
      return mockStore.connectCurrentUserBox(email) as BoxConnection
    }
    try {
      return await apiClient<BoxConnection>('/api/box/connect', { method: 'POST', body: JSON.stringify({ email }) })
    } catch {
      return mockStore.connectCurrentUserBox(email) as BoxConnection
    }
  },

  async disconnectBox(): Promise<{ success: boolean; message: string }> {
    if (isMockMode()) {
      return mockStore.disconnectCurrentUserBox()
    }
    try {
      return await apiClient<{ success: boolean; message: string }>('/api/box/disconnect', { method: 'DELETE' })
    } catch {
      return mockStore.disconnectCurrentUserBox()
    }
  },
}
