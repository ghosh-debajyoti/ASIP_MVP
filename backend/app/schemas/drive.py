from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class DriveSyncStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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


class DriveConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    connected: bool
    connection_id: Optional[str] = None
    google_user_id: Optional[str] = None
    google_email: Optional[str] = None
    profile_picture: Optional[str] = None
    connection_status: str = "disconnected"
    connected_at: Optional[str] = None
    last_synced_at: Optional[str] = None
    is_cws_shared: bool = False
    configured: bool = True
    setup_guide: Optional[str] = None
    app_user_id: Optional[str] = None
    user_name: Optional[str] = None


class DriveConnectResponse(BaseModel):
    auth_url: str
    state: str
    configured: bool = True
    message: str = "Google OAuth authorization URL generated."
    setup_guide: Optional[str] = None


class DriveFileItem(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    name: str
    mime_type: str = Field(..., alias="mimeType")
    is_folder: bool = False
    size: Optional[int] = None
    web_view_link: Optional[str] = Field(None, alias="webViewLink")
    thumbnail_url: Optional[str] = Field(None, alias="thumbnailLink")
    icon_link: Optional[str] = Field(None, alias="iconLink")
    created_time: Optional[str] = Field(None, alias="createdTime")
    modified_time: Optional[str] = Field(None, alias="modifiedTime")
    parent_id: Optional[str] = None
    already_imported: bool = False


class DriveBreadcrumb(BaseModel):
    id: str
    name: str


class DriveFilesListResponse(BaseModel):
    files: List[DriveFileItem]
    next_page_token: Optional[str] = None
    current_folder: Optional[DriveBreadcrumb] = None
    breadcrumbs: List[DriveBreadcrumb] = []
    total_count: int
    success: bool = True


class DriveImportRequest(BaseModel):
    file_ids: List[str]
    target_folder_id: Optional[str] = None
    share_to_cws: bool = False
    photographer: Optional[str] = None
    location: Optional[str] = None
    programme: Optional[str] = None
    run_cloud_vision: bool = False


class DriveImportResponse(BaseModel):
    imported_count: int
    skipped_count: int
    total_selected: int
    imported_items: List[Dict[str, Any]] = []
    skipped_items: List[Dict[str, Any]] = []
    message: str
    success: bool = True


class DriveSyncHistoryItem(BaseModel):
    id: str
    started_at: str
    completed_at: Optional[str] = None
    status: str
    files_scanned: int
    files_added: int
    files_updated: int
    files_skipped: int = 0
    triggered_by: Optional[str] = None
    error_details: Optional[str] = None


class DriveIntegrationStatusResponse(BaseModel):
    api_key_configured: bool
    oauth_configured: bool
    public_drive_access_available: bool
    private_drive_access_available: bool
    user_connected: bool
    connection_status: str = "disconnected"
    google_email: Optional[str] = None
    supported_image_mime_types: List[str] = []
    max_import_file_size_bytes: int
    oauth_notice: Optional[str] = None
    success: bool = True


class DrivePublicImportRequest(BaseModel):
    file_ids: List[str]
    share_to_cws: bool = False
    photographer: Optional[str] = None
    location: Optional[str] = None
    programme: Optional[str] = None
    run_cloud_vision: bool = False


class DrivePublicFolderIndexRequest(BaseModel):
    share_to_cws: bool = True
    run_cloud_vision: bool = True
    photographer: Optional[str] = None
    location: Optional[str] = None
    programme: Optional[str] = None


class DrivePublicFolderIndexResponse(BaseModel):
    job_id: str
    folder_id: str
    folder_name: str
    status: str
    execution_mode: str = "in_process_background_task"
    durable: bool = False
    message: str
    success: bool = True


class DriveSyncJobStatusResponse(DriveSyncHistoryItem):
    execution_mode: str = "in_process_background_task"
    durable: bool = False
    error_count: int = 0
    success: bool = True
