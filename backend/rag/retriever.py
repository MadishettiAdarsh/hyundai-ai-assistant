"""Vector similarity retriever backed by Supabase pgvector."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from database.repositories import VectorSearchRepository
from rag.embedder import EmbeddingProvider
from schemas.chat import SourceCitation


@dataclass
class RetrievedChunk:
    id: str
    document_id: str
    filename: str
    vehicle_model: str
    page_number: int
    chunk_number: int
    content: str
    similarity: float

    def to_citation(self) -> SourceCitation:
        excerpt = self.content[:280].strip()
        if len(self.content) > 280:
            excerpt += "..."
        return SourceCitation(
            document_id=str(self.document_id),
            filename=self.filename,
            vehicle_model=self.vehicle_model,
            page_number=int(self.page_number),
            chunk_number=int(self.chunk_number),
            similarity=round(float(self.similarity), 4),
            excerpt=excerpt,
        )


class VectorRetriever:
    """Performs semantic vector similarity retrieval over indexed Hyundai brochures."""

    def __init__(
        self,
        vector_repo: VectorSearchRepository,
        embedder: EmbeddingProvider,
        default_threshold: float = 0.25,
        default_top_k: int = 10,
    ):
        self.vector_repo = vector_repo
        self.embedder = embedder
        self.default_threshold = default_threshold
        self.default_top_k = default_top_k

    @staticmethod
    def _row_to_chunk(row: Dict[str, Any]) -> RetrievedChunk:
        return RetrievedChunk(
            id=str(row["id"]),
            document_id=str(row["document_id"]),
            filename=str(row.get("original_filename") or row.get("filename") or "brochure.pdf"),
            vehicle_model=str(row["vehicle_model"]),
            page_number=int(row["page_number"]),
            chunk_number=int(row["chunk_number"]),
            content=str(row["content"]),
            similarity=float(row.get("similarity", 0.0)),
        )

    def retrieve(
        self,
        user_id: str,
        query: str,
        vehicle_models: Optional[List[str]] = None,
        document_ids: Optional[List[str]] = None,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> List[RetrievedChunk]:
        query_vector = self.embedder.embed_query(query)
        rows = self.vector_repo.match_chunks(
            user_id=user_id,
            query_embedding=query_vector,
            match_threshold=threshold if threshold is not None else self.default_threshold,
            match_count=top_k if top_k is not None else self.default_top_k,
            vehicle_models=vehicle_models,
            document_ids=document_ids,
        )
        return [self._row_to_chunk(row) for row in rows]

    def retrieve_multi(
        self,
        user_id: str,
        queries: List[str],
        vehicle_models: Optional[List[str]] = None,
        document_ids: Optional[List[str]] = None,
        per_query_k: int = 6,
        max_total: int = 18,
        threshold: Optional[float] = None,
    ) -> List[RetrievedChunk]:
        """Run multiple semantic queries and merge/deduplicate by chunk ID."""
        if not queries:
            return []
        query_vectors = self.embedder.embed_texts(queries)
        deduped: Dict[str, RetrievedChunk] = {}

        for vector in query_vectors:
            rows = self.vector_repo.match_chunks(
                user_id=user_id,
                query_embedding=vector,
                match_threshold=threshold if threshold is not None else self.default_threshold,
                match_count=per_query_k,
                vehicle_models=vehicle_models,
                document_ids=document_ids,
            )
            for row in rows:
                chunk = self._row_to_chunk(row)
                key = f"{chunk.document_id}:{chunk.chunk_number}"
                if key not in deduped or chunk.similarity > deduped[key].similarity:
                    deduped[key] = chunk

        merged = sorted(deduped.values(), key=lambda c: c.similarity, reverse=True)
        return merged[:max_total]


def format_chunks_for_prompt(chunks: List[RetrievedChunk]) -> str:
    """Format retrieved brochure chunks with explicit document and page attribution."""
    if not chunks:
        return "NO MATCHING BROCHURE EXCERPTS FOUND."

    blocks: List[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        blocks.append(
            f"--- EXCERPT {idx} ---\n"
            f"Source Document: {chunk.filename}\n"
            f"Vehicle Model: {chunk.vehicle_model}\n"
            f"Page Number: {chunk.page_number}\n"
            f"Similarity Score: {chunk.similarity:.3f}\n"
            f"Content:\n{chunk.content}"
        )
    return "\n\n".join(blocks)
