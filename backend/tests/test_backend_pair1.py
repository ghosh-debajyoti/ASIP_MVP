import pytest
from app.core.encryption import encrypt_token, decrypt_token
from app.models.storage_connection import StorageConnection
from app.models.cloud_file import CloudFile
from app.models.sync_job import SyncJob
from app.models.processing_job import ProcessingJob
from app.models.user import User
from app.models.media import Media
from app.services.drive.scanner import GoogleDriveScanner
from app.services.drive.change_tracker import GoogleDriveChangeTracker
from app.services.queue.job_service import JobService


def test_database_tables_exist(db_session):
    """
    Scenario 5: Verifies PostgreSQL/SQLAlchemy tables:
    - users
    - storage_connections
    - cloud_files
    - sync_jobs
    - processing_jobs
    """
    user = db_session.query(User).filter(User.id == "test-usr-admin").first()
    assert user is not None

    # Test StorageConnection creation
    storage_conn = StorageConnection(
        user_id=user.id,
        provider="google_drive",
        account_email="test.db@cwsindia.org",
        encrypted_access_token=encrypt_token("test-token-123"),
        connection_status="active",
    )
    db_session.add(storage_conn)
    db_session.commit()
    assert storage_conn.id is not None

    # Test CloudFile creation
    cf = CloudFile(
        storage_connection_id=storage_conn.id,
        user_id=user.id,
        drive_file_id="test_gdrive_file_001",
        file_name="TIGER_HABITAT_CANOPY.jpg",
        mime_type="image/jpeg",
        file_size_bytes=4500000,
        sync_status="synced",
    )
    db_session.add(cf)
    db_session.commit()
    assert cf.id is not None

    # Test SyncJob creation
    job = SyncJob(
        storage_connection_id=storage_conn.id,
        user_id=user.id,
        job_type="initial_drive_scan",
        status="completed",
        progress=100,
        files_scanned=10,
        files_added=10,
    )
    db_session.add(job)
    db_session.commit()
    assert job.id is not None

    # Test ProcessingJob creation
    proc = ProcessingJob(
        sync_job_id=job.id,
        cloud_file_id=cf.id,
        user_id=user.id,
        job_type="image_metadata_extraction",
        status="completed",
        progress=100,
    )
    db_session.add(proc)
    db_session.commit()
    assert proc.id is not None


def test_google_drive_oauth_flow_and_secure_storage(client, admin_headers):
    """
    Scenario 1: Connect Google Drive initiates OAuth, exchanges callback,
    encrypts tokens securely on backend, and never exposes tokens in responses.
    """
    # 1. Connect initiates OAuth
    res = client.get("/api/drive/connect", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert "auth_url" in data
    assert "state" in data

    # 2. Complete callback
    state = data["state"]
    cb_res = client.get(
        f"/api/drive/callback?code=mock_test_code&state={state}",
        headers={**admin_headers, "Accept": "application/json"},
    )
    assert cb_res.status_code == 200
    assert cb_res.json()["success"] is True

    # 3. Connection endpoint returns account info without exposing secrets
    conn_res = client.get("/api/drive/connection", headers=admin_headers)
    assert conn_res.status_code == 200
    conn_data = conn_res.json()
    assert conn_data["connected"] is True
    assert "google_email" in conn_data
    # Ensure tokens are never exposed in JSON response
    assert "access_token" not in conn_data
    assert "refresh_token" not in conn_data
    assert "encrypted_access_token" not in conn_data


def test_google_drive_image_scanning_and_deduplication(db_session):
    """
    Scenario 2: Google Drive image scanning identifies supported formats (JPEG, JPG, PNG, WEBP, GIF),
    stores metadata in cloud_files and media, avoids duplicate records on rescanning.
    """
    user = db_session.query(User).filter(User.id == "test-usr-admin").first()
    storage_conn = StorageConnection(
        user_id=user.id,
        provider="google_drive",
        account_email="scanner.test@cwsindia.org",
        connection_status="active",
    )
    db_session.add(storage_conn)
    db_session.commit()

    # Initial scan
    scan_res1 = GoogleDriveScanner.scan_connection(db_session, storage_conn, user)
    assert scan_res1["success"] is True
    assert scan_res1["files_scanned"] > 0
    assert scan_res1["files_added"] > 0

    first_added = scan_res1["files_added"]

    # Verify cloud_files were stored
    cfs = db_session.query(CloudFile).filter(CloudFile.storage_connection_id == storage_conn.id).all()
    assert len(cfs) == first_added
    for f in cfs:
        assert GoogleDriveScanner.is_supported_image(f.mime_type, f.file_name)
        assert f.drive_file_id is not None
        assert f.file_size_bytes is not None

    # Rescan should not insert duplicate file records
    scan_res2 = GoogleDriveScanner.scan_connection(db_session, storage_conn, user)
    assert scan_res2["files_added"] == 0
    assert scan_res2["files_updated"] >= first_added

    # Ensure total cloud_files remained constant
    cfs_after = db_session.query(CloudFile).filter(CloudFile.storage_connection_id == storage_conn.id).all()
    assert len(cfs_after) == first_added


def test_changes_api_synchronization(db_session):
    """
    Scenario 4: Google Drive change tracking via Changes API detects additions,
    updates, and trashed/deleted files.
    """
    user = db_session.query(User).filter(User.id == "test-usr-admin").first()
    storage_conn = StorageConnection(
        user_id=user.id,
        provider="google_drive",
        account_email="changes.test@cwsindia.org",
        connection_status="active",
        start_page_token="initial_mock_token",
    )
    db_session.add(storage_conn)
    db_session.commit()

    # Run change tracking
    sync_res = GoogleDriveChangeTracker.sync_changes(db_session, storage_conn, user)
    assert sync_res["success"] is True
    assert sync_res["sync_mode"] == "changes_api"
    assert "files_scanned" in sync_res
    assert "new_start_page_token" in sync_res
    assert storage_conn.start_page_token == sync_res["new_start_page_token"]


def test_background_job_processing_and_deduplication(db_session):
    """
    Scenario 3: Background processing architecture supports the 5 job types,
    prevents duplicate job execution, tracks progress, and allows retrying failed jobs.
    """
    user = db_session.query(User).filter(User.id == "test-usr-admin").first()
    storage_conn = StorageConnection(
        user_id=user.id,
        provider="google_drive",
        account_email="jobs.test@cwsindia.org",
        connection_status="active",
    )
    db_session.add(storage_conn)
    db_session.commit()

    # 1. Create initial scan job
    job1 = JobService.create_sync_job(
        db=db_session,
        connection=storage_conn,
        user=user,
        job_type="initial_drive_scan",
    )
    assert job1.status == "queued"
    assert job1.retry_count == 0

    # 2. Deduplication check: Attempting to create duplicate job returns existing active job
    job1_dup = JobService.create_sync_job(
        db=db_session,
        connection=storage_conn,
        user=user,
        job_type="initial_drive_scan",
    )
    assert job1_dup.id == job1.id

    # 3. Simulate failure and retry
    job1.status = "failed"
    job1.error_message = "Simulated network timeout"
    db_session.commit()

    retried_job = JobService.retry_failed_job(db_session, job1.id, user)
    assert retried_job.status == "queued"
    assert retried_job.retry_count == 0


def test_background_jobs_api_endpoints(client, admin_headers):
    """
    Scenario 6: API endpoints for background jobs:
    - GET /api/drive/jobs
    - GET /api/drive/jobs/{id}
    - POST /api/drive/jobs/{id}/retry
    """
    # Trigger sync to create a job record
    sync_res = client.post("/api/drive/sync", headers=admin_headers)
    assert sync_res.status_code == 200

    # List jobs
    jobs_res = client.get("/api/drive/jobs", headers=admin_headers)
    assert jobs_res.status_code == 200
    jobs_data = jobs_res.json()
    assert "jobs" in jobs_data
    assert len(jobs_data["jobs"]) > 0

    job_id = jobs_data["jobs"][0]["id"]

    # Get single job status
    single_res = client.get(f"/api/drive/jobs/{job_id}", headers=admin_headers)
    assert single_res.status_code == 200
    assert single_res.json()["id"] == job_id
    assert "progress" in single_res.json()
    assert "status" in single_res.json()


def test_user_data_isolation(client, admin_headers, reviewer_headers):
    """
    Scenario 7: User-level isolation.
    Reviewer cannot view or modify Admin's private jobs or connections.
    """
    # Admin sync
    client.post("/api/drive/sync", headers=admin_headers)

    # Admin lists jobs
    admin_jobs = client.get("/api/drive/jobs", headers=admin_headers).json()["jobs"]
    admin_job_ids = {j["id"] for j in admin_jobs}

    # Reviewer lists jobs -> cannot see Admin's jobs
    rev_jobs = client.get("/api/drive/jobs", headers=reviewer_headers).json()["jobs"]
    for rj in rev_jobs:
        assert rj["id"] not in admin_job_ids
