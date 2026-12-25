from typing import Optional, List, Literal
from pydantic import BaseModel, Field, ConfigDict


class FactVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    fact_id: str
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    changed_by: Optional[str] = None
    change_reason: Optional[str] = None
    created_at: str


class FactItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    fact_value: str
    description: Optional[str] = None
    category: str  # Programme, Statistics, Conservation, Organisation
    reporting_period: str
    source_document_name: str
    source_drive_file_id: Optional[str] = None
    source_url: str
    original_url: Optional[str] = None
    source_available: bool = True
    display_url: str = "Original source unavailable"
    source_published_at: Optional[str] = None
    display_publication_date: str = "Date unavailable"
    source_modified_at: Optional[str] = None
    display_modified_date: str = "Date unavailable"
    source_indexed_at: Optional[str] = None
    archive_ingested_at: Optional[str] = None
    supporting_excerpt: Optional[str] = None
    approval_status: str  # approved, pending, outdated
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    last_reviewed_at: Optional[str] = None
    created_by: Optional[str] = None
    created_at: str
    updated_at: str
    versions: Optional[List[FactVersionResponse]] = None


class FactCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    fact_value: str = Field(..., min_length=1)
    description: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=64)
    reporting_period: str = Field(..., max_length=128)
    source_document_name: str = Field(..., max_length=255)
    source_drive_file_id: Optional[str] = Field(None, max_length=255)
    source_url: str = Field(..., min_length=1, max_length=1024)
    source_published_at: Optional[str] = Field(None, max_length=64)
    source_modified_at: Optional[str] = Field(None, max_length=64)
    source_indexed_at: Optional[str] = Field(None, max_length=64)
    supporting_excerpt: Optional[str] = None


class FactUpdate(BaseModel):
    title: Optional[str] = None
    fact_value: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    reporting_period: Optional[str] = None
    source_document_name: Optional[str] = None
    source_drive_file_id: Optional[str] = None
    source_url: Optional[str] = None
    source_published_at: Optional[str] = None
    source_modified_at: Optional[str] = None
    source_indexed_at: Optional[str] = None
    supporting_excerpt: Optional[str] = None
    change_reason: Optional[str] = "Updated institutional fact content"


class FactReviewAction(BaseModel):
    reviewer: Optional[str] = None
    reason: Optional[str] = None


class FactListResponse(BaseModel):
    items: List[FactItemResponse]
    total: int
    page: int = 1
    page_size: int = 20
    success: bool = True


class FactualQuestionRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)
    include_verified_media: bool = True
    verify_sources: bool = False
    selected_document_names: Optional[List[str]] = None
    selected_fact_ids: Optional[List[str]] = None


class EvidenceSourceAttribution(BaseModel):
    source_id: str
    source_type: Literal["approved_fact", "verified_media"]
    approval_status: str = "approved"
    title: str
    record_title: str
    source_provider: Optional[str] = None
    drive_file_id: Optional[str] = None
    original_url: Optional[str] = None
    source_available: bool = False
    display_url: str = "Original source unavailable"
    accessibility_status: str = "reference_only"
    accessibility_message: Optional[str] = None
    publication_date: Optional[str] = None
    display_publication_date: str = "Date unavailable"
    source_modified_at: Optional[str] = None
    display_modified_date: str = "Date unavailable"
    source_indexed_at: Optional[str] = None
    archive_ingested_at: Optional[str] = None
    supporting_excerpt: Optional[str] = None
    reporting_period: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    usage_rights_status: Optional[str] = None
    external_use_status: Optional[str] = None


class DocumentedClaim(BaseModel):
    claim_id: str
    statement: str
    category: str
    reporting_period: Optional[str] = None
    supporting_excerpt: Optional[str] = None
    source_ids: List[str] = Field(default_factory=list)


class ConflictDetail(BaseModel):
    topic: str
    summary: str
    conflicting_fact_ids: List[str] = Field(default_factory=list)
    values: List[str] = Field(default_factory=list)


class FactualAnswerResponse(BaseModel):
    success: bool = True
    question: str
    evidence_status: Literal[
        "supported",
        "insufficient_evidence",
        "no_evidence_found",
        "conflicting_evidence",
        "source_inaccessible",
    ]
    sufficient_evidence: bool = False
    sufficiency_reason: Optional[str] = None
    answer_summary: str
    fallback_message: Optional[str] = None
    documented_facts: List[DocumentedClaim] = Field(default_factory=list)
    sources: List[EvidenceSourceAttribution] = Field(default_factory=list)
    conflicts: List[ConflictDetail] = Field(default_factory=list)
    missing_details: List[str] = Field(default_factory=list)
    recommended_evidence: Optional[str] = None
    generated_by: str = "grounded_archive_retrieval"


class FactSourceDocumentSummary(BaseModel):
    document_key: str
    document_id: str
    source_document_name: str
    source_drive_file_id: Optional[str] = None
    original_url: Optional[str] = None
    source_available: bool = False
    display_url: str = "Original source unavailable"
    indexing_status: str = "indexed"
    approval_status: str = "unknown"
    usable_for_answers: bool = False
    restricted_access: bool = False
    source_attribution: Optional[str] = None
    fact_count: int = 0
    fact_ids: List[str] = Field(default_factory=list)
    categories: List[str] = Field(default_factory=list)
    reporting_periods: List[str] = Field(default_factory=list)
    source_published_at: Optional[str] = None
    display_publication_date: str = "Date unavailable"
    source_modified_at: Optional[str] = None
    display_modified_date: str = "Date unavailable"
    source_indexed_at: Optional[str] = None
    archive_ingested_at: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    sample_excerpts: List[str] = Field(default_factory=list)


class FactSourceDocumentsResponse(BaseModel):
    success: bool = True
    documents: List[FactSourceDocumentSummary] = Field(default_factory=list)
    approved_count: int = 0
    excluded_count: int = 0
    status_breakdown: dict[str, int] = Field(default_factory=dict)


class FactExtractRequest(BaseModel):
    source_document_name: str = Field(..., min_length=1, max_length=255)
    document_text: str = Field(..., min_length=10, max_length=20000)
    category: str = Field("Conservation", min_length=1, max_length=64)
    reporting_period: str = Field(..., min_length=1, max_length=128)
    source_drive_file_id: Optional[str] = Field(None, max_length=255)
    source_url: str = Field("", max_length=1024)
    source_published_at: Optional[str] = Field(None, max_length=64)
    source_modified_at: Optional[str] = Field(None, max_length=64)
    max_candidates: int = Field(5, ge=1, le=10)


class FactExtractResponse(BaseModel):
    success: bool = True
    extracted_count: int = 0
    skipped_duplicates: int = 0
    items: List[FactItemResponse] = Field(default_factory=list)
    recommended_evidence: Optional[str] = None
    generated_by: str = "grounded_archive_retrieval"
