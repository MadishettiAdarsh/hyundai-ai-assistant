"""Service for conversational RAG chat with follow-up handling and source citations."""

from typing import List, Optional
from fastapi import HTTPException, status

from core.security import AuthenticatedUser
from database.repositories import ConversationRepository, DocumentRepository, ProfileRepository
from rag.generator import RAGGenerator
from rag.retriever import RetrievedChunk, VectorRetriever
from schemas.chat import (
    ChatMessageOut,
    ChatRequest,
    ChatResponse,
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationOut,
    SourceCitation,
)


class ChatService:
    """Manages conversations, follow-up contextualization, vector retrieval, and grounded answers."""

    def __init__(
        self,
        conv_repo: ConversationRepository,
        doc_repo: DocumentRepository,
        profile_repo: ProfileRepository,
        retriever: VectorRetriever,
        generator: RAGGenerator,
    ):
        self.conv_repo = conv_repo
        self.doc_repo = doc_repo
        self.profile_repo = profile_repo
        self.retriever = retriever
        self.generator = generator

    @staticmethod
    def _to_message_out(row: dict) -> ChatMessageOut:
        raw_citations = row.get("citations") or []
        citations = [
            SourceCitation(**c) if isinstance(c, dict) else c for c in raw_citations
        ]
        return ChatMessageOut(
            id=str(row["id"]),
            conversation_id=str(row["conversation_id"]),
            role=str(row["role"]),
            content=str(row["content"]),
            citations=citations,
            metadata=row.get("metadata") or {},
            created_at=str(row["created_at"]),
        )

    def _detect_mentioned_models(
        self, query: str, user_id: str, explicit_models: Optional[List[str]]
    ) -> List[str]:
        if explicit_models:
            return explicit_models
        available = self.doc_repo.get_user_vehicle_models(user_id)
        q_lower = query.lower()
        matched: List[str] = []
        for item in available:
            model_name = str(item.get("vehicle_model", "")).strip()
            if not model_name:
                continue
            # Match full model name or short token like "alcazar", "creta", "i20", "aura"
            short = model_name.lower().replace("hyundai", "").strip()
            if model_name.lower() in q_lower or (short and short in q_lower):
                matched.append(model_name)
        return matched

    def _retrieve_balanced_chunks(
        self,
        user_id: str,
        search_query: str,
        vehicle_models: Optional[List[str]],
        document_ids: Optional[List[str]],
    ) -> List[RetrievedChunk]:
        mentioned = self._detect_mentioned_models(search_query, user_id, vehicle_models)
        if len(mentioned) >= 2:
            # Ensure balanced retrieval from each mentioned vehicle brochure
            per_model_chunks: dict[str, RetrievedChunk] = {}
            for model in mentioned[:4]:
                model_chunks = self.retriever.retrieve(
                    user_id=user_id,
                    query=f"{model} {search_query}",
                    vehicle_models=[model],
                    document_ids=document_ids,
                    top_k=6,
                )
                for c in model_chunks:
                    key = f"{c.document_id}:{c.chunk_number}"
                    if key not in per_model_chunks or c.similarity > per_model_chunks[key].similarity:
                        per_model_chunks[key] = c
            if per_model_chunks:
                return sorted(per_model_chunks.values(), key=lambda c: c.similarity, reverse=True)[:16]

        # For broad cross-model questions (e.g. "Which vehicle is suitable..."), sample across all models
        q_lower = search_query.lower()
        is_cross_model_query = not mentioned and any(
            kw in q_lower
            for kw in ("which vehicle", "which car", "which hyundai", "recommend", "suitable", "compare")
        )
        if is_cross_model_query:
            available = self.doc_repo.get_user_vehicle_models(user_id)
            per_model_chunks = {}
            for item in available[:6]:
                model = str(item.get("vehicle_model", "")).strip()
                if not model:
                    continue
                model_chunks = self.retriever.retrieve(
                    user_id=user_id,
                    query=f"{model} {search_query}",
                    vehicle_models=[model],
                    document_ids=document_ids,
                    top_k=3,
                )
                for c in model_chunks:
                    key = f"{c.document_id}:{c.chunk_number}"
                    if key not in per_model_chunks or c.similarity > per_model_chunks[key].similarity:
                        per_model_chunks[key] = c
            if per_model_chunks:
                return sorted(per_model_chunks.values(), key=lambda c: c.similarity, reverse=True)[:16]

        return self.retriever.retrieve(
            user_id=user_id,
            query=search_query,
            vehicle_models=vehicle_models or None,
            document_ids=document_ids or None,
        )

    def send_message(self, user: AuthenticatedUser, req: ChatRequest) -> ChatResponse:
        self.profile_repo.ensure_profile(user_id=user.user_id, email=user.email)

        if req.conversation_id:
            conv = self.conv_repo.get_conversation(
                conversation_id=req.conversation_id, user_id=user.user_id
            )
            if not conv:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found.",
                )
            history_rows = self.conv_repo.get_messages(
                conversation_id=req.conversation_id, user_id=user.user_id, limit=20
            )
        else:
            title = req.message.strip()[:80]
            conv = self.conv_repo.create_conversation(user_id=user.user_id, title=title)
            history_rows = []

        conversation_id = str(conv["id"])
        history_pairs = [
            {"role": m["role"], "content": m["content"]}
            for m in history_rows
            if m.get("role") in ("user", "assistant")
        ]

        # Contextualize follow-up queries using recent conversation history
        search_query = self.generator.contextualize_query(req.message, history_pairs)

        chunks = self._retrieve_balanced_chunks(
            user_id=user.user_id,
            search_query=search_query,
            vehicle_models=req.vehicle_models,
            document_ids=req.document_ids,
        )

        answer_text, has_evidence = self.generator.generate_chat_answer(
            question=req.message,
            chunks=chunks,
            history=history_pairs,
        )

        citations = [c.to_citation() for c in chunks]
        citations_dicts = [c.model_dump() for c in citations]

        user_msg_row = self.conv_repo.add_message(
            conversation_id=conversation_id,
            user_id=user.user_id,
            role="user",
            content=req.message,
        )
        assistant_msg_row = self.conv_repo.add_message(
            conversation_id=conversation_id,
            user_id=user.user_id,
            role="assistant",
            content=answer_text,
            citations=citations_dicts,
            metadata={
                "search_query": search_query,
                "retrieved_chunks": len(chunks),
                "has_sufficient_evidence": has_evidence,
            },
        )
        self.conv_repo.touch_conversation(conversation_id, user.user_id)

        return ChatResponse(
            conversation_id=conversation_id,
            user_message=self._to_message_out(user_msg_row),
            assistant_message=self._to_message_out(assistant_msg_row),
            citations=citations,
            has_sufficient_evidence=has_evidence,
        )

    def list_conversations(self, user: AuthenticatedUser) -> ConversationListResponse:
        rows = self.conv_repo.list_conversations(user_id=user.user_id)
        return ConversationListResponse(
            conversations=[ConversationOut(**r) for r in rows]
        )

    def get_conversation_detail(
        self, user: AuthenticatedUser, conversation_id: str
    ) -> ConversationDetailResponse:
        conv = self.conv_repo.get_conversation(
            conversation_id=conversation_id, user_id=user.user_id
        )
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )
        msgs = self.conv_repo.get_messages(
            conversation_id=conversation_id, user_id=user.user_id, limit=100
        )
        return ConversationDetailResponse(
            conversation=ConversationOut(**conv),
            messages=[self._to_message_out(m) for m in msgs],
        )

    def delete_conversation(self, user: AuthenticatedUser, conversation_id: str) -> dict:
        conv = self.conv_repo.get_conversation(
            conversation_id=conversation_id, user_id=user.user_id
        )
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )
        deleted = self.conv_repo.delete_conversation(
            conversation_id=conversation_id, user_id=user.user_id
        )
        return {"deleted": deleted, "conversation_id": conversation_id}
