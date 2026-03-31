"""
Health check route.
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.models import HealthResponse
from app.config import settings

router = APIRouter()


@router.options("/health")
async def options_health():
    """Handle OPTIONS requests for health endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """Return system health and status information."""
    rag_engine = request.app.state.rag_engine

    return HealthResponse(
        status="healthy",
        embedding_model=settings.EMBEDDING_MODEL,
        llm_model=rag_engine.model_name or settings.LLM_MODEL,
        document_count=rag_engine.total_documents,
        total_chunks=rag_engine.total_chunks,
    )
