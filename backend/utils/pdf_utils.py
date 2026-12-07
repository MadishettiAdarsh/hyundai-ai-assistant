"""PDF file validation, hashing, and filename sanitization utilities."""

import hashlib
import re
from pathlib import Path
from fastapi import HTTPException, status


PDF_MAGIC_HEADER = b"%PDF-"


def sanitize_filename(filename: str) -> str:
    """Return a storage-safe filename preserving extension."""
    base = Path(filename or "brochure.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    if not cleaned:
        cleaned = "brochure.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:160]


def compute_sha256(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


def validate_pdf_upload(
    filename: str,
    content_type: str,
    file_bytes: bytes,
    max_size_bytes: int,
) -> None:
    """Validate uploaded PDF file type, magic header, non-emptiness, and size."""
    if not filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file extension. Only .pdf brochure files are supported.",
        )

    allowed_mimes = {"application/pdf", "application/x-pdf", "application/octet-stream", ""}
    if content_type and content_type.lower() not in allowed_mimes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content type '{content_type}'. Only application/pdf is allowed.",
        )

    if not file_bytes or len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )

    if len(file_bytes) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"PDF file exceeds maximum allowed size of {max_mb} MB.",
        )

    # Check PDF signature within first 1024 bytes (some PDFs have leading BOM/whitespace)
    if PDF_MAGIC_HEADER not in file_bytes[:1024]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file content. File header does not match a valid PDF document.",
        )
