"""FastAPI dependency factories for repositories, RAG components, and services."""

from fastapi import Depends, HTTPException, status

from core.config import Settings, get_settings
from core.errors import GeminiConfigurationError
from database.repositories import (
    ConversationRepository,
    DocumentRepository,
    ProfileRepository,
    VectorSearchRepository,
)
from database.supabase_client import SupabaseConfigurationError, get_supabase_client
from rag.embedder import get_embedder
from rag.generator import RAGGenerator, get_llm_client
from rag.retriever import VectorRetriever
from services.chat_service import ChatService
from services.document_service import DocumentService
from services.vehicle_agent_service import VehicleAgentService


def _get_client_or_503(settings: Settings):
    try:
        return get_supabase_client(settings)
    except SupabaseConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


def get_document_service(settings: Settings = Depends(get_settings)) -> DocumentService:
    client = _get_client_or_503(settings)
    doc_repo = DocumentRepository(client, storage_bucket=settings.SUPABASE_STORAGE_BUCKET)
    profile_repo = ProfileRepository(client)
    try:
        embedder = get_embedder(settings)
    except GeminiConfigurationError:
        embedder = None
    return DocumentService(
        doc_repo=doc_repo,
        profile_repo=profile_repo,
        embedder=embedder,
        settings=settings,
    )


def _get_retriever_and_generator(settings: Settings):
    client = _get_client_or_503(settings)
    try:
        embedder = get_embedder(settings)
        llm = get_llm_client(settings)
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    vector_repo = VectorSearchRepository(client)
    retriever = VectorRetriever(
        vector_repo=vector_repo,
        embedder=embedder,
        default_threshold=settings.RAG_MATCH_THRESHOLD,
        default_top_k=settings.RAG_TOP_K,
    )
    generator = RAGGenerator(llm=llm)
    return client, retriever, generator


def get_chat_service(settings: Settings = Depends(get_settings)) -> ChatService:
    client, retriever, generator = _get_retriever_and_generator(settings)
    return ChatService(
        conv_repo=ConversationRepository(client),
        doc_repo=DocumentRepository(client, storage_bucket=settings.SUPABASE_STORAGE_BUCKET),
        profile_repo=ProfileRepository(client),
        retriever=retriever,
        generator=generator,
    )


def get_conversation_service_readonly(
    settings: Settings = Depends(get_settings),
) -> ChatService:
    """Allows listing/reading/deleting conversations even if AI keys are not yet configured."""
    client = _get_client_or_503(settings)
    return ChatService(
        conv_repo=ConversationRepository(client),
        doc_repo=DocumentRepository(client, storage_bucket=settings.SUPABASE_STORAGE_BUCKET),
        profile_repo=ProfileRepository(client),
        retriever=None,  # type: ignore[arg-type]
        generator=None,  # type: ignore[arg-type]
    )


def get_vehicle_agent_service(
    settings: Settings = Depends(get_settings),
) -> VehicleAgentService:
    client, retriever, generator = _get_retriever_and_generator(settings)
    return VehicleAgentService(
        doc_repo=DocumentRepository(client, storage_bucket=settings.SUPABASE_STORAGE_BUCKET),
        retriever=retriever,
        generator=generator,
    )
