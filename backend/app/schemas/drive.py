from typing import Optional
from pydantic import BaseModel


class DriveSyncStatusResponse(BaseModel):
    connected: bool = True
    account_email: Optional[str] = "archive.media@cwsindia.org"
    target_folder_name: Optional[str] = "CWS_Wildlife_Media_Master_Archive"
    target_folder_id: Optional[str] = "cws-drive-root-folder-001"
    last_sync_timestamp: Optional[str] = None
    sync_state: str = "idle"  # idle, syncing, success, error
    files_scanned: int = 0
    new_indexed: int = 0
    updated_indexed: int = 0
    error_message: Optional[str] = None
    job_id: Optional[str] = None
    success: bool = True

    class Config:
        from_attributes = True
