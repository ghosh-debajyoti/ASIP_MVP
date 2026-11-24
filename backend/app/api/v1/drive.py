from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.drive import DriveSyncStatusResponse
from app.services.drive.drive_indexer import DriveIndexerService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/drive", tags=["Google Drive Integration"])


@router.get("/sync-status", response_model=DriveSyncStatusResponse)
def get_drive_sync_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves connection status and latest Google Drive synchronisation metrics."""
    return DriveIndexerService.get_sync_status(db)


@router.post("/sync", response_model=DriveSyncStatusResponse)
def trigger_drive_synchronisation(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor"])),
):
    """
    Triggers manual Google Drive synchronisation.
    Discovers newly added media files, verifies unique file IDs,
    and updates the searchable metadata index without modifying original Drive files.
    """
    return DriveIndexerService.perform_sync(db, current_user, sync_type="manual")
