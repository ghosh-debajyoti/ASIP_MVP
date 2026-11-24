from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.services.media.image_management_service import ImageManagementService
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/categories", tags=["Categories Taxonomy"])


@router.get("", response_model=List[Dict[str, Any]])
def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves all classification taxonomy categories including the initial 10:
    1. Research Friendly
    2. Social Media Friendly
    3. Professional
    4. Educational
    5. Marketing & Advertising
    6. Personal
    7. Nature & Wildlife
    8. Documents & Screenshots
    9. Events & Photography
    10. Creative & Design
    """
    return ImageManagementService.get_categories(db)
