"""Supabase client factory for backend database, vector search, and storage."""

from functools import lru_cache
from typing import Optional
from supabase import Client, create_client

from core.config import Settings, get_settings


class SupabaseConfigurationError(RuntimeError):
    """Raised when required Supabase credentials are not configured."""


def create_supabase_client(settings: Settings) -> Client:
    if not settings.SUPABASE_URL:
        raise SupabaseConfigurationError(
            "SUPABASE_URL is not configured. Set SUPABASE_URL in backend/.env."
        )
    key = settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY
    if not key:
        raise SupabaseConfigurationError(
            "SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_ANON_KEY) is not configured in backend/.env."
        )
    return create_client(settings.SUPABASE_URL, key)


@lru_cache()
def _cached_client(url: str, key: str) -> Client:
    return create_client(url, key)


def get_supabase_client(settings: Optional[Settings] = None) -> Client:
    cfg = settings or get_settings()
    if not cfg.SUPABASE_URL:
        raise SupabaseConfigurationError(
            "SUPABASE_URL is not configured. Set SUPABASE_URL in backend/.env."
        )
    key = cfg.SUPABASE_SERVICE_ROLE_KEY or cfg.SUPABASE_ANON_KEY
    if not key:
        raise SupabaseConfigurationError(
            "SUPABASE_SERVICE_ROLE_KEY is not configured in backend/.env."
        )
    return _cached_client(cfg.SUPABASE_URL, key)
