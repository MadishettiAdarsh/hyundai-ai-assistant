"""FastAPI entrypoint for Hyundai AI Automotive Assistant - SmartDrive AI."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import get_settings
from core.errors import GeminiConfigurationError, GeminiRateLimitError
from core.logging import logger
from routers import chat, documents, health, vehicles

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Intelligent Hyundai automotive consultant powered by Retrieval-Augmented Generation (RAG), "
        "PyMuPDF brochure indexing, pgvector similarity search, and Google Gemini Free Tier APIs."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(GeminiRateLimitError)
async def gemini_rate_limit_handler(_request: Request, exc: GeminiRateLimitError):
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": str(exc)},
    )


@app.exception_handler(GeminiConfigurationError)
async def gemini_config_handler(_request: Request, exc: GeminiConfigurationError):
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal server error occurred."},
    )


app.include_router(health.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(vehicles.router)


@app.get("/", tags=["System"])
async def root():
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }
