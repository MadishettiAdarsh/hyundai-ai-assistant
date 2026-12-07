"""Service for uploading, validating, extracting, embedding, and deleting Hyundai PDF brochures."""

from typing import Optional
import uuid
from fastapi import HTTPException, status

from core.config import Settings
from core.errors import GeminiConfigurationError, GeminiRateLimitError
from core.logging import logger
from core.security import AuthenticatedUser
from database.repositories import DocumentRepository, ProfileRepository
from rag.chunker import chunk_extracted_pages, extract_pages_from_pdf
from rag.embedder import EmbeddingProvider
from schemas.documents import (
    DocumentChunkPreview,
    DocumentDeleteResponse,
    DocumentDetailOut,
    DocumentListResponse,
    DocumentOut,
    DocumentReindexResponse,
)
from utils.pdf_utils import compute_sha256, sanitize_filename, validate_pdf_upload


class DocumentService:
    """Handles end-to-end PDF brochure lifecycle."""

    def __init__(
        self,
        doc_repo: DocumentRepository,
        profile_repo: ProfileRepository,
        embedder: Optional[EmbeddingProvider],
        settings: Settings,
    ):
        self.doc_repo = doc_repo
        self.profile_repo = profile_repo
        self.embedder = embedder
        self.settings = settings

    def _process_pdf_bytes(
        self,
        document_id: str,
        user_id: str,
        vehicle_model: str,
        original_filename: str,
        pdf_bytes: bytes,
    ) -> DocumentOut:
        """Extract text, chunk with page numbers, embed, and store vectors."""
        try:
            if self.embedder is None:
                raise GeminiConfigurationError(
                    "GEMINI_API_KEY is not configured. Cannot generate vector embeddings."
                )

            pages, total_pages = extract_pages_from_pdf(pdf_bytes)
            if not pages:
                raise ValueError(
                    "No extractable text was found in this PDF. Scanned image-only PDFs are not supported without OCR."
                )

            chunks = chunk_extracted_pages(
                pages=pages,
                vehicle_model=vehicle_model,
                original_filename=original_filename,
                chunk_size=self.settings.CHUNK_SIZE,
                chunk_overlap=self.settings.CHUNK_OVERLAP,
            )
            if not chunks:
                raise ValueError("PDF text extraction produced zero valid chunks.")

            texts = [c.content for c in chunks]
            vectors = self.embedder.embed_texts(texts)
            if len(vectors) != len(chunks):
                raise RuntimeError("Mismatch between chunk count and generated embedding vectors.")

            chunk_rows = [
                {
                    "document_id": document_id,
                    "user_id": user_id,
                    "vehicle_model": vehicle_model,
                    "page_number": chunk.page_number,
                    "chunk_number": chunk.chunk_number,
                    "content": chunk.content,
                    "metadata": {
                        **chunk.metadata,
                        "embedding_model": self.settings.GEMINI_EMBEDDING_MODEL,
                        "embedding_dimensions": self.settings.GEMINI_EMBEDDING_DIMENSIONS,
                    },
                    "embedding": vector,
                }
                for chunk, vector in zip(chunks, vectors)
            ]

            self.doc_repo.delete_chunks_by_document(document_id, user_id)
            inserted_count = self.doc_repo.insert_chunks(chunk_rows)

            updated = self.doc_repo.update_document(
                document_id=document_id,
                user_id=user_id,
                updates={
                    "processing_status": "completed",
                    "error_message": None,
                    "page_count": total_pages,
                    "chunk_count": inserted_count,
                },
            )
            if not updated:
                raise RuntimeError("Failed to update document status after indexing.")
            logger.info(
                "Processed brochure '%s' (%s): %d pages, %d chunks indexed.",
                original_filename,
                vehicle_model,
                total_pages,
                inserted_count,
            )
            return DocumentOut(**updated)

        except GeminiRateLimitError as exc:
            logger.warning("Gemini free-tier quota hit while processing %s: %s", document_id, exc)
            self.doc_repo.update_document(
                document_id=document_id,
                user_id=user_id,
                updates={
                    "processing_status": "failed",
                    "error_message": str(exc)[:1000],
                },
            )
            raise
        except Exception as exc:
            logger.exception("PDF processing failed for document %s: %s", document_id, exc)
            self.doc_repo.delete_chunks_by_document(document_id, user_id)
            failed_row = self.doc_repo.update_document(
                document_id=document_id,
                user_id=user_id,
                updates={
                    "processing_status": "failed",
                    "error_message": str(exc)[:1000],
                },
            )
            if failed_row:
                return DocumentOut(**failed_row)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Document processing failed: {exc}",
            ) from exc

    def upload_and_process(
        self,
        user: AuthenticatedUser,
        filename: str,
        content_type: str,
        file_bytes: bytes,
        vehicle_model: str,
    ) -> DocumentOut:
        clean_model = (vehicle_model or "").strip()
        if not clean_model:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle model name is required.",
            )

        validate_pdf_upload(
            filename=filename,
            content_type=content_type,
            file_bytes=file_bytes,
            max_size_bytes=self.settings.max_upload_size_bytes,
        )

        self.profile_repo.ensure_profile(user_id=user.user_id, email=user.email)

        file_hash = compute_sha256(file_bytes)
        duplicate = self.doc_repo.find_duplicate(user_id=user.user_id, file_hash=file_hash)
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Duplicate brochure detected: '{duplicate['original_filename']}' "
                    f"for {duplicate['vehicle_model']} is already uploaded."
                ),
            )

        document_id = str(uuid.uuid4())
        safe_name = sanitize_filename(filename)
        storage_path = f"{user.user_id}/{document_id}/{safe_name}"

        # Persist original PDF in Supabase Storage before indexing
        try:
            self.doc_repo.upload_pdf_to_storage(storage_path=storage_path, file_bytes=file_bytes)
        except Exception as exc:
            logger.exception("Supabase Storage upload failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to upload PDF to persistent storage: {exc}",
            ) from exc

        doc_record = self.doc_repo.create_document(
            {
                "id": document_id,
                "user_id": user.user_id,
                "original_filename": filename or safe_name,
                "vehicle_model": clean_model,
                "file_size": len(file_bytes),
                "file_hash": file_hash,
                "mime_type": "application/pdf",
                "storage_path": storage_path,
                "processing_status": "processing",
                "page_count": 0,
                "chunk_count": 0,
            }
        )

        return self._process_pdf_bytes(
            document_id=doc_record["id"],
            user_id=user.user_id,
            vehicle_model=clean_model,
            original_filename=doc_record["original_filename"],
            pdf_bytes=file_bytes,
        )

    def retry_document(self, user: AuthenticatedUser, document_id: str) -> DocumentOut:
        doc = self.doc_repo.get_document(document_id=document_id, user_id=user.user_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        self.doc_repo.update_document(
            document_id=document_id,
            user_id=user.user_id,
            updates={"processing_status": "processing", "error_message": None},
        )
        pdf_bytes = self.doc_repo.download_pdf_from_storage(doc["storage_path"])
        return self._process_pdf_bytes(
            document_id=document_id,
            user_id=user.user_id,
            vehicle_model=doc["vehicle_model"],
            original_filename=doc["original_filename"],
            pdf_bytes=pdf_bytes,
        )

    def list_documents(
        self,
        user: AuthenticatedUser,
        vehicle_model: Optional[str] = None,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
    ) -> DocumentListResponse:
        rows = self.doc_repo.list_documents(
            user_id=user.user_id,
            vehicle_model=vehicle_model,
            status=status_filter,
            search=search,
        )
        docs = [DocumentOut(**row) for row in rows]
        models = sorted({d.vehicle_model for d in docs if d.processing_status == "completed"})
        return DocumentListResponse(documents=docs, total=len(docs), available_models=models)

    def get_document_detail(
        self, user: AuthenticatedUser, document_id: str
    ) -> DocumentDetailOut:
        doc = self.doc_repo.get_document(document_id=document_id, user_id=user.user_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        chunks = self.doc_repo.get_document_chunks_preview(
            document_id=document_id, user_id=user.user_id, limit=25
        )
        return DocumentDetailOut(
            document=DocumentOut(**doc),
            chunks_preview=[DocumentChunkPreview(**c) for c in chunks],
        )

    def delete_document(
        self, user: AuthenticatedUser, document_id: str
    ) -> DocumentDeleteResponse:
        doc = self.doc_repo.get_document(document_id=document_id, user_id=user.user_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        # Explicitly clean up vectors, storage blob, and document metadata
        self.doc_repo.delete_chunks_by_document(document_id=document_id, user_id=user.user_id)
        self.doc_repo.delete_pdf_from_storage(doc["storage_path"])
        deleted = self.doc_repo.delete_document_record(
            document_id=document_id, user_id=user.user_id
        )
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete document record.",
            )
        return DocumentDeleteResponse(
            deleted=True,
            document_id=document_id,
            message=f"Deleted '{doc['original_filename']}' and its indexed vector chunks.",
        )

    def reindex_all_documents(self, user: AuthenticatedUser) -> DocumentReindexResponse:
        """Safely re-index all stored brochures for a user with the current Gemini embedding model."""
        if self.embedder is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GEMINI_API_KEY is not configured. Cannot re-index embeddings.",
            )

        docs = self.doc_repo.list_documents(user_id=user.user_id)
        reindexed_ids: list[str] = []
        failed_count = 0

        for doc in docs:
            doc_id = doc["id"]
            try:
                pdf_bytes = self.doc_repo.download_pdf_from_storage(doc["storage_path"])
                result = self._process_pdf_bytes(
                    document_id=doc_id,
                    user_id=user.user_id,
                    vehicle_model=doc["vehicle_model"],
                    original_filename=doc["original_filename"],
                    pdf_bytes=pdf_bytes,
                )
                if result.processing_status == "completed":
                    reindexed_ids.append(doc_id)
                else:
                    failed_count += 1
            except GeminiRateLimitError:
                raise
            except Exception as exc:
                logger.warning("Re-indexing failed for document %s: %s", doc_id, exc)
                failed_count += 1

        return DocumentReindexResponse(
            embedding_model=self.settings.GEMINI_EMBEDDING_MODEL,
            embedding_dimensions=self.settings.GEMINI_EMBEDDING_DIMENSIONS,
            total_documents=len(docs),
            reindexed_count=len(reindexed_ids),
            failed_count=failed_count,
            document_ids=reindexed_ids,
            message=(
                f"Re-indexed {len(reindexed_ids)} of {len(docs)} documents using "
                f"{self.settings.GEMINI_EMBEDDING_MODEL} ({self.settings.GEMINI_EMBEDDING_DIMENSIONS}-dim)."
            ),
        )
