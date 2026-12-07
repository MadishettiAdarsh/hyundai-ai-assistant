"""RAG Chat and conversation history API endpoints."""

from fastapi import APIRouter, Depends

from core.dependencies import get_chat_service, get_conversation_service_readonly
from core.security import AuthenticatedUser, get_current_user
from schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationDetailResponse,
    ConversationListResponse,
)
from services.chat_service import ChatService

router = APIRouter(prefix="/api", tags=["Chat & Conversations"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_brochures(
    request: ChatRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    """Ask an automotive question grounded in uploaded Hyundai brochures via RAG."""
    return service.send_message(user=current_user, req=request)


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChatService = Depends(get_conversation_service_readonly),
):
    """List past consultations for the authenticated user."""
    return service.list_conversations(user=current_user)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChatService = Depends(get_conversation_service_readonly),
):
    """Retrieve a conversation and its full message history."""
    return service.get_conversation_detail(
        user=current_user, conversation_id=conversation_id
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChatService = Depends(get_conversation_service_readonly),
):
    """Clear/delete a conversation and all of its messages."""
    return service.delete_conversation(user=current_user, conversation_id=conversation_id)
