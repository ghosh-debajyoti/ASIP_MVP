import { apiClient, isMockMode } from './api'
import { mockStore } from '../mocks/mockStore'
import { DriveSyncStatus } from '../types/drive'

export const driveService = {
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
}
