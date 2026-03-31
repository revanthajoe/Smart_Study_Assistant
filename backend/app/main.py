"""
FastAPI application factory.
Sets up the app with lifespan, middleware, and routers.
"""

import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.limiter import limiter
from app.services.rag_engine import RAGEngine
from app.services.chat_history import ChatHistoryManager
from app.services.document_processor import DocumentProcessor
from app.routes import upload, query, chat, health

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup, clean up on shutdown."""
    logger.info("Starting IntelliLearn backend...")

    # Initialize services
    rag_engine = RAGEngine()
    rag_engine.initialize()

    chat_manager = ChatHistoryManager()
    doc_processor = DocumentProcessor()

    # Attach to app state for dependency injection
    app.state.rag_engine = rag_engine
    app.state.chat_manager = chat_manager
    app.state.doc_processor = doc_processor

    logger.info("All services initialized successfully.")
    yield

    # Cleanup
    logger.info("Shutting down IntelliLearn backend...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="IntelliLearn - Smart Study Assistant API",
        description="AI-powered study companion using RAG for intelligent document Q&A.",
        version="2.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # Add rate limiter
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_error_handler)

    # Request ID middleware for tracing
    @app.middleware("http")
    async def add_request_id_middleware(request: Request, call_next):
        """Middleware to add request ID for tracing."""
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # CORS response headers middleware - add CORS headers to all responses
    @app.middleware("http")
    async def add_cors_headers(request: Request, call_next):
        """Add CORS headers to all responses."""
        response = await call_next(request)
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Request-ID"
        response.headers["Access-Control-Max-Age"] = "3600"
        return response

    # Include routers
    app.include_router(health.router, tags=["Health"])
    app.include_router(upload.router, tags=["Upload"])
    app.include_router(query.router, tags=["Query"])
    app.include_router(chat.router, tags=["Chat History"])

    # Add exception handler for validation errors
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """Handle validation errors with proper formatting."""
        # CORSMiddleware handles CORS headers for all requests including OPTIONS
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {
                        "loc": list(error["loc"]),
                        "msg": error["msg"],
                        "type": error["type"],
                    }
                    for error in exc.errors()
                ],
                "request_id": getattr(request.state, "request_id", "unknown"),
            },
        )

    @app.get("/")
    async def root():
        """Root endpoint with API info."""
        return {
            "name": "IntelliLearn API",
            "version": "2.0.0",
            "docs": "/docs",
            "health": "/health"
        }

    return app


async def _rate_limit_error_handler(request: Request, exc: RateLimitExceeded):
    """Custom rate limit error handler."""
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Rate limit exceeded. Too many requests.",
            "error_id": str(uuid.uuid4()),
            "timestamp": datetime.utcnow().isoformat(),
        }
    )



# Create the app instance
app = create_app()
