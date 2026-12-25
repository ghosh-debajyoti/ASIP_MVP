from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User
from app.schemas.fact import (
    FactCreate,
    FactUpdate,
    FactReviewAction,
    FactItemResponse,
    FactListResponse,
    FactualQuestionRequest,
    FactualAnswerResponse,
    FactSourceDocumentsResponse,
    FactExtractRequest,
    FactExtractResponse,
)
from app.services.facts.facts_service import FactsService
from app.services.facts.factual_answer_service import FactualAnswerService
from app.api.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/facts", tags=["Approved Facts Register"])


@router.get("", response_model=FactListResponse)
def list_facts(
    search: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    approval_status: Optional[str] = Query(None),
    reporting_period: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("recently_updated"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves institutional facts and statistics.
    For ordinary viewer staff, returns Approved records by default.
    Reviewers and editors can filter across pending and outdated states.
    """
    search_term = search or q
    return FactsService.get_facts_list(
        db=db,
        search=search_term,
        category=category,
        approval_status=approval_status,
        reporting_period=reporting_period,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
        user=current_user,
    )


@router.get("/documents", response_model=FactSourceDocumentsResponse)
def list_fact_source_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Lists indexed source documents and their approval statuses from accessible facts.
    Only documents marked Approved are eligible for factual answering.
    """
    return FactsService.get_source_documents(db=db, user=current_user)


@router.post("/extract", response_model=FactExtractResponse, status_code=status.HTTP_201_CREATED)
def extract_facts_from_document(
    payload: FactExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Deterministically extracts sourced candidate fact statements and verbatim
    supporting excerpts from submitted document text. Extracted facts always start
    in Pending state until approved by an authorized reviewer.
    """
    return FactsService.extract_and_index_facts_from_text(db=db, data=payload.model_dump(), user=current_user)


@router.post("/ask", response_model=FactualAnswerResponse)
def ask_factual_question(
    payload: FactualQuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Answers factual questions strictly from approved institutional facts and
    authorized verified media with source attribution, date verification, and
    explicit evidence-insufficiency reporting.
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


@router.get("/{fact_id}", response_model=FactItemResponse)
def get_fact_details(
    fact_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves full fact record, source document traceability, and change version history."""
    return FactsService.get_fact_by_id(db, fact_id, user=current_user)


@router.post("", response_model=FactItemResponse, status_code=status.HTTP_201_CREATED)
def create_fact(
    payload: FactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Creates an institutional fact in Pending state.
    Requires traceable source document name and reporting period.
    """
    return FactsService.create_fact(db, payload.model_dump(), current_user)


@router.patch("/{fact_id}", response_model=FactItemResponse)
def update_fact(
    fact_id: str,
    payload: FactUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "editor", "reviewer"])),
):
    """
    Updates fact information. Preserves historical snapshot in version history.
    If the fact was previously Approved, updates automatically trigger re-review (Pending).
    """
    return FactsService.update_fact(db, fact_id, payload.model_dump(exclude_unset=True), current_user)


@router.post("/{fact_id}/approve", response_model=FactItemResponse)
def approve_fact(
    fact_id: str,
    payload: Optional[FactReviewAction] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """
    Formally authorises a fact as Approved.
    Enforces role restriction and prevents creators from approving their own submitted facts.
    """
    reviewer_name = payload.reviewer if payload else None
    return FactsService.approve_fact(db, fact_id, reviewer_name, current_user)


@router.post("/{fact_id}/mark-outdated", response_model=FactItemResponse)
def mark_fact_outdated(
    fact_id: str,
    payload: Optional[FactReviewAction] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "reviewer"])),
):
    """
    Flags an institutional fact as Outdated / Superseded.
    Maintains historical traceability without silent deletion.
    """
    reviewer_name = payload.reviewer if payload else None
    reason = payload.reason if payload else None
    return FactsService.mark_fact_outdated(db, fact_id, reviewer_name, reason, current_user)
