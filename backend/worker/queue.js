import { driveQueue } from './worker.js';

/**
 * Enqueue initial drive scan job with deduplication
 */
export async function enqueueDriveScan(connectionId, userId, options = {}) {
  const jobKey = `initial_scan:${connectionId}`;
  return driveQueue.add(
    'initial_drive_scan',
    {
      jobType: 'initial_drive_scan',
      connectionId,
      userId,
      ...options,
    },
    {
      jobId: jobKey, // Deduplication key
      attempts: 3,
      backoff: { type: 'exponential', delay: 2000 },
    }
  );
}

/**
 * Enqueue incremental drive sync job with deduplication
 */
export async function enqueueDriveSync(connectionId, userId, options = {}) {
  const jobKey = `incremental_sync:${connectionId}`;
  return driveQueue.add(
    'incremental_drive_sync',
    {
      jobType: 'incremental_drive_sync',
      connectionId,
      userId,
      ...options,
    },
    {
      jobId: jobKey,
      attempts: 3,
      backoff: { type: 'exponential', delay: 2000 },
    }
  );
}

/**
 * Enqueue image metadata extraction
 */
export async function enqueueMetadataExtract(cloudFileId, userId, options = {}) {
  return driveQueue.add(
    'image_metadata_extraction',
    {
      jobType: 'image_metadata_extraction',
      cloudFileId,
      userId,
      ...options,
    },
    {
      attempts: 3,
      backoff: { type: 'exponential', delay: 1000 },
    }
  );
}

/**
 * Enqueue AI classification prep
 */
export async function enqueueAiClassification(cloudFileId, userId, options = {}) {
  return driveQueue.add(
    'ai_classification_prep',
    {
      jobType: 'ai_classification_prep',
      cloudFileId,
      userId,
      ...options,
    },
    {
      attempts: 3,
      backoff: { type: 'exponential', delay: 1500 },
    }
  );
}

/**
 * Enqueue failed job retry
 */
export async function enqueueJobRetry(syncJobId, options = {}) {
  return driveQueue.add(
    'failed_job_retry',
    {
      jobType: 'failed_job_retry',
      syncJobId,
      ...options,
    },
    {
      attempts: 2,
    }
  );
}
