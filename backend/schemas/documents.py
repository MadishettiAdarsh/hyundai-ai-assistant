"""Schemas for PDF brochure document management."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    id: str
    user_id: str
    original_filename: str
    vehicle_model: str
    file_size: int
    file_hash: str
    mime_type: str = "application/pdf"
    storage_path: str
    processing_status: str
    error_message: Optional[str] = None
    page_count: int = 0
    chunk_count: int = 0
    upload_timestamp: str
    updated_at: Optional[str] = None


class DocumentChunkPreview(BaseModel):
    id: str
    document_id: str
    vehicle_model: str
    page_number: int
    chunk_number: int
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DocumentDetailOut(BaseModel):
    document: DocumentOut
    chunks_preview: List[DocumentChunkPreview] = Field(default_factory=list)


class DocumentListResponse(BaseModel):
    documents: List[DocumentOut]
    total: int
    available_models: List[str] = Field(default_factory=list)


class DocumentDeleteResponse(BaseModel):
    deleted: bool
    document_id: str
    message: str


class DocumentReindexResponse(BaseModel):
    embedding_model: str
    embedding_dimensions: int
    total_documents: int
    reindexed_count: int
    failed_count: int
    document_ids: List[str] = Field(default_factory=list)
    message: str
