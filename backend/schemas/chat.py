"""Schemas for RAG chat and conversation history."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SourceCitation(BaseModel):
    document_id: str
    filename: str
    vehicle_model: str
    page_number: int
    chunk_number: int
    similarity: float
    excerpt: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    vehicle_models: Optional[List[str]] = None
    document_ids: Optional[List[str]] = None


class ChatMessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    citations: List[SourceCitation] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str


class ChatResponse(BaseModel):
    conversation_id: str
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    citations: List[SourceCitation] = Field(default_factory=list)
    has_sufficient_evidence: bool = True


class ConversationOut(BaseModel):
    id: str
    user_id: str
    title: str
    created_at: str
    updated_at: str


class ConversationListResponse(BaseModel):
    conversations: List[ConversationOut]


class ConversationDetailResponse(BaseModel):
    conversation: ConversationOut
    messages: List[ChatMessageOut]
