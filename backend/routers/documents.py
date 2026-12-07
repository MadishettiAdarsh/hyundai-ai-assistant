"""Document management API endpoints for Hyundai PDF brochures."""

from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from core.dependencies import get_document_service
from core.security import AuthenticatedUser, get_current_user
from schemas.documents import (
    DocumentDeleteResponse,
    DocumentDetailOut,
    DocumentListResponse,
    DocumentOut,
    DocumentReindexResponse,
)
from services.document_service import DocumentService

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    vehicle_model: str = Form(..., min_length=1, max_length=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
):
    """Upload, store, extract, chunk, embed, and index a Hyundai PDF brochure."""
    file_bytes = await file.read()
    return service.upload_and_process(
        user=current_user,
        filename=file.filename or "brochure.pdf",
        content_type=file.content_type or "",
        file_bytes=file_bytes,
        vehicle_model=vehicle_model,
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    vehicle_model: Optional[str] = Query(default=None),
    processing_status: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
):
    """List uploaded Hyundai brochure documents for the authenticated user."""
    return service.list_documents(
        user=current_user,
        vehicle_model=vehicle_model,
        status_filter=processing_status,
        search=search,
    )


@router.post("/reindex", response_model=DocumentReindexResponse)
async def reindex_documents(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
):
    """Safely re-index all stored user brochures using the configured Gemini embedding model."""
    return service.reindex_all_documents(user=current_user)


@router.get("/{document_id}", response_model=DocumentDetailOut)
async def get_document(
    document_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
):
    """Get document metadata and extracted chunk previews."""
    return service.get_document_detail(user=current_user, document_id=document_id)


@router.post("/{document_id}/retry", response_model=DocumentOut)
async def retry_document(
    document_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
):
    """Retry processing for a failed or pending PDF brochure stored in Supabase Storage."""
    return service.retry_document(user=current_user, document_id=document_id)


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(
    document_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
):
    """Delete a brochure document, its Storage object, and all associated vector chunks."""
    return service.delete_document(user=current_user, document_id=document_id)
