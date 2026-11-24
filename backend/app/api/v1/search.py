from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.services.search.search_service import UnifiedSearchService
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/search", tags=["Global Search"])


@router.get("")
def unified_search(
    q: Optional[str] = Query("", alias="q"),
    search: Optional[str] = Query(None),
    search_mode: Optional[str] = Query("keyword"),
    mode: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    storage_source: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Global cross-module search endpoint returning grouped results across
    AI-classified media records and institutional facts.
    Supports search_mode: 'keyword', 'visual', or 'nlp' (semantic vector search).
    """
    search_term = search or q or ""
    effective_mode = mode or search_mode or "keyword"
    return UnifiedSearchService.global_search(
        db=db,
        query=search_term,
        search_mode=effective_mode,
        category=category,
        storage_source=storage_source,
        limit_per_module=limit,
        user=current_user,
    )
