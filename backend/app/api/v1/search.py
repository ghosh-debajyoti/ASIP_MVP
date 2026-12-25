from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.fact import FactualQuestionRequest, FactualAnswerResponse
from app.services.facts.factual_answer_service import FactualAnswerService
from app.services.search.search_service import UnifiedSearchService
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/search", tags=["Global Search"])


@router.get("")
def unified_search(
    q: Optional[str] = Query("", alias="q"),
    search: Optional[str] = Query(None),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Global cross-module search endpoint returning grouped results across
    wildlife media records and institutional facts.
    """
    search_term = search or q or ""
    return UnifiedSearchService.global_search(
        db=db,
        query=search_term,
        limit_per_module=limit,
        user=current_user,
    )


@router.post("/ask", response_model=FactualAnswerResponse)
def ask_archive_question(
    payload: FactualQuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Unified grounded Q&A endpoint delegating to FactualAnswerService so search
    and Q&A interfaces enforce identical evidence and insufficiency rules.
    """
    return FactualAnswerService.answer_question(
        db=db,
        question=payload.question,
        user=current_user,
        include_verified_media=payload.include_verified_media,
        verify_sources=payload.verify_sources,
        selected_document_names=payload.selected_document_names,
        selected_fact_ids=payload.selected_fact_ids,
    )
