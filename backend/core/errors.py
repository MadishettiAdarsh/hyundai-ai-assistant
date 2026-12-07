"""Shared domain exceptions for free-tier Gemini configuration and quota handling."""

from google.genai.errors import APIError


class GeminiConfigurationError(RuntimeError):
    """Raised when GEMINI_API_KEY or model settings are missing or invalid."""


class GeminiRateLimitError(RuntimeError):
    """Raised when the Google Gemini API free-tier rate limit or quota is reached."""


def raise_for_gemini_api_error(exc: APIError, operation: str = "Gemini API request") -> None:
    """Translate google-genai APIError into clear free-tier-aware exceptions without paid fallback."""
    status_code = getattr(exc, "code", None)
    msg = str(exc)
    msg_lower = msg.lower()
    if status_code == 429 or "resource_exhausted" in msg_lower or "quota" in msg_lower or "rate limit" in msg_lower:
        raise GeminiRateLimitError(
            "Google Gemini free-tier rate limit or daily quota reached. "
            "Please wait a moment and retry, or check your project quota in Google AI Studio. "
            "SmartDrive AI runs strictly on the Gemini free tier and never switches to paid providers."
        ) from exc
    if status_code in (401, 403) or "api key" in msg_lower or "permission" in msg_lower:
        raise GeminiConfigurationError(
            f"Google Gemini authentication failed during {operation}. Verify GEMINI_API_KEY in backend/.env."
        ) from exc
    raise RuntimeError(f"{operation} failed ({status_code or 'APIError'}): {msg}") from exc
