"""
Chat history routes — CRUD for chat sessions with improved error handling.
"""

import logging
import uuid
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.models import (
    ChatHistoryResponse,
    ChatSession as ChatSessionModel,
    CreateSessionResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat")


@router.options("/sessions")
async def options_sessions():
    """Handle OPTIONS requests for sessions endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.options("/sessions/{session_id}")
async def options_session_detail():
    """Handle OPTIONS requests for session detail endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.get("/sessions")
async def list_sessions(request: Request):
    """List all chat sessions."""
    chat_manager = request.app.state.chat_manager
    request_id = getattr(request.state, 'request_id', 'unknown')
    
    try:
        sessions = chat_manager.list_sessions()
        logger.info(f"[{request_id}] Listed {len(sessions)} sessions")
        return sessions
    except Exception as e:
        logger.error(f"[{request_id}] Error listing sessions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list sessions")


@router.post("/sessions", response_model=CreateSessionResponse)
async def create_session(request: Request):
    """Create a new chat session."""
    chat_manager = request.app.state.chat_manager
    request_id = getattr(request.state, 'request_id', 'unknown')
    
    try:
        session_id = chat_manager.create_session()
        logger.info(f"[{request_id}] Created session: {session_id}")
        return CreateSessionResponse(session_id=session_id)
    except Exception as e:
        logger.error(f"[{request_id}] Error creating session: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create session")


@router.get("/sessions/{session_id}")
async def get_session_history(request: Request, session_id: str):
    """Get the full message history of a chat session."""
    chat_manager = request.app.state.chat_manager
    request_id = getattr(request.state, 'request_id', 'unknown')

    # Validate session_id format
    try:
        uuid.UUID(session_id)
    except ValueError:
        logger.warning(f"[{request_id}] Invalid session ID format: {session_id}")
        raise HTTPException(status_code=400, detail="Invalid session ID format")

    try:
        history = chat_manager.get_history(session_id)

        if history is None:
            logger.warning(f"[{request_id}] Session not found: {session_id}")
            raise HTTPException(status_code=404, detail="Session not found.")

        logger.info(f"[{request_id}] Retrieved history for session: {session_id}")
        return history
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{request_id}] Error retrieving history: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve session history")


@router.delete("/sessions/{session_id}")
async def delete_session(request: Request, session_id: str):
    """Delete a chat session and all its messages."""
    chat_manager = request.app.state.chat_manager
    request_id = getattr(request.state, 'request_id', 'unknown')

    # Validate session_id format
    try:
        uuid.UUID(session_id)
    except ValueError:
        logger.warning(f"[{request_id}] Invalid session ID format: {session_id}")
        raise HTTPException(status_code=400, detail="Invalid session ID format")

    try:
        success = chat_manager.delete_session(session_id)

        if not success:
            logger.warning(f"[{request_id}] Session not found for deletion: {session_id}")
            raise HTTPException(status_code=404, detail="Session not found.")

        logger.info(f"[{request_id}] Deleted session: {session_id}")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{request_id}] Error deleting session: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete session")
