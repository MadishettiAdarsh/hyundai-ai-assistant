"""System health check endpoint."""

from fastapi import APIRouter, Depends
from core.config import Settings, get_settings

router = APIRouter(tags=["System"])


@router.get("/health")
async def health_check(settings: Settings = Depends(get_settings)):
    """Return service health and non-sensitive integration readiness flags."""
    gemini_ready = bool(settings.GEMINI_API_KEY)
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "tier": "free-tier-only",
        "models": {
            "generation_model": settings.GEMINI_MODEL,
            "embedding_model": settings.GEMINI_EMBEDDING_MODEL,
            "embedding_dimensions": settings.GEMINI_EMBEDDING_DIMENSIONS,
        },
        "integrations": {
            "supabase_configured": bool(
                settings.SUPABASE_URL
                and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY)
            ),
            "gemini_configured": gemini_ready,
            "gemini_embeddings_configured": gemini_ready
            and bool(settings.GEMINI_EMBEDDING_MODEL)
            and settings.GEMINI_EMBEDDING_DIMENSIONS == 1536,
        },
    }
