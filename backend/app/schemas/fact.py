from typing import Optional, List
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


class FactUpdate(BaseModel):
    title: Optional[str] = None
    fact_value: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    reporting_period: Optional[str] = None
    source_document_name: Optional[str] = None
    source_drive_file_id: Optional[str] = None
    source_url: Optional[str] = None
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
