"""PDF text extraction using PyMuPDF and page-aware text chunking."""

from dataclasses import dataclass, field
import re
from typing import Any, Dict, List
import pymupdf as fitz  # PyMuPDF
from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass
class ExtractedPage:
    page_number: int
    text: str


@dataclass
class DocumentChunkData:
    page_number: int
    chunk_number: int
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)


def clean_extracted_text(text: str) -> str:
    """Normalize extracted PDF text while preserving meaningful line structure."""
    if not text:
        return ""
    # Remove null bytes and weird control characters except newlines/tabs
    cleaned = text.replace("\x00", "")
    cleaned = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    # Normalize Windows/Mac line endings
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse horizontal runs of spaces/tabs
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    # Strip trailing spaces per line
    cleaned = "\n".join(line.strip() for line in cleaned.split("\n"))
    # Collapse 3+ consecutive blank lines into 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_pages_from_pdf(pdf_bytes: bytes) -> tuple[List[ExtractedPage], int]:
    """Extract cleaned text per page from PDF bytes using PyMuPDF.

    Returns:
        (pages_with_text, total_page_count)
    """
    pages: List[ExtractedPage] = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        total_pages = len(doc)
        for idx, page in enumerate(doc):
            raw_text = page.get_text("text") or ""
            cleaned = clean_extracted_text(raw_text)
            if cleaned:
                pages.append(ExtractedPage(page_number=idx + 1, text=cleaned))
    return pages, total_pages


def chunk_extracted_pages(
    pages: List[ExtractedPage],
    vehicle_model: str,
    original_filename: str,
    chunk_size: int = 900,
    chunk_overlap: int = 180,
) -> List[DocumentChunkData]:
    """Split extracted pages into overlapping chunks preserving exact page numbers."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "; ", ", ", " ", ""],
        length_function=len,
    )

    chunks: List[DocumentChunkData] = []
    chunk_index = 0
    for page in pages:
        split_texts = splitter.split_text(page.text)
        for part_idx, chunk_text in enumerate(split_texts):
            normalized = chunk_text.strip()
            if not normalized:
                continue
            chunks.append(
                DocumentChunkData(
                    page_number=page.page_number,
                    chunk_number=chunk_index,
                    content=normalized,
                    metadata={
                        "vehicle_model": vehicle_model,
                        "original_filename": original_filename,
                        "page_number": page.page_number,
                        "page_part": part_idx + 1,
                    },
                )
            )
            chunk_index += 1
    return chunks
