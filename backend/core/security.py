"""Authentication and JWT verification for Supabase Auth tokens."""

from dataclasses import dataclass
from typing import Optional
import jwt
from jwt import PyJWKClient
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.config import Settings, get_settings
from core.logging import logger
from database.supabase_client import get_supabase_client

bearer_scheme = HTTPBearer(auto_error=False)

_jwks_client: Optional[PyJWKClient] = None


@dataclass
class AuthenticatedUser:
    """Verified user identity derived strictly from the authentication token."""

    user_id: str
    email: str = ""
    role: str = "authenticated"


def _get_jwks_client(supabase_url: str) -> Optional[PyJWKClient]:
    global _jwks_client
    if not supabase_url:
        return None
    if _jwks_client is None:
        jwks_url = f"{supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
        _jwks_client = PyJWKClient(jwks_url, cache_keys=True)
    return _jwks_client


def verify_supabase_jwt(token: str, settings: Settings) -> AuthenticatedUser:
    """Verify a Supabase JWT using HS256 secret, JWKS, or Supabase Auth API."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Peek at header to determine signing algorithm
    try:
        unverified_header = jwt.get_unverified_header(token)
        alg = unverified_header.get("alg", "HS256")
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token format: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # 1. Symmetric HS256 verification via SUPABASE_JWT_SECRET
    if alg.startswith("HS") and settings.SUPABASE_JWT_SECRET:
        try:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=[alg],
                options={"verify_aud": False},
            )
            user_id = payload.get("sub")
            if not user_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token missing subject claim.",
                )
            return AuthenticatedUser(
                user_id=str(user_id),
                email=str(payload.get("email", "")),
                role=str(payload.get("role", "authenticated")),
            )
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token has expired.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

    # 2. Asymmetric RS256 / ES256 verification via Supabase JWKS
    if not alg.startswith("HS") and settings.SUPABASE_URL:
        try:
            jwks_client = _get_jwks_client(settings.SUPABASE_URL)
            if jwks_client is not None:
                signing_key = jwks_client.get_signing_key_from_jwt(token)
                payload = jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=[alg],
                    options={"verify_aud": False},
                )
                user_id = payload.get("sub")
                if user_id:
                    return AuthenticatedUser(
                        user_id=str(user_id),
                        email=str(payload.get("email", "")),
                        role=str(payload.get("role", "authenticated")),
                    )
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token has expired.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        except Exception as exc:
            logger.debug("JWKS verification fallback triggered: %s", exc)

    # 3. Fallback to Supabase Auth user verification endpoint
    if settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY):
        try:
            client = get_supabase_client(settings)
            user_response = client.auth.get_user(token)
            if user_response and getattr(user_response, "user", None):
                user = user_response.user
                return AuthenticatedUser(
                    user_id=str(user.id),
                    email=str(getattr(user, "email", "") or ""),
                    role=str(getattr(user, "role", "authenticated") or "authenticated"),
                )
        except Exception as exc:
            logger.warning("Supabase Auth token verification failed: %s", exc)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """FastAPI dependency returning the authenticated user or raising 401."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return verify_supabase_jwt(credentials.credentials, settings)
