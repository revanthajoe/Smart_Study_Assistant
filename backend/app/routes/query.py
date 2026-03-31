"""
Query routes — standard and streaming Q&A endpoints with validation.
"""

import time
import json
import asyncio
import logging
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Request, Body
from fastapi.responses import StreamingResponse, JSONResponse

from app.models import QueryRequest, QueryResponse
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.options("/query")
async def options_query():
    """Handle OPTIONS requests for query endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.options("/query/stream")
async def options_query_stream():
    """Handle OPTIONS requests for query stream endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.post("/query", response_model=QueryResponse)
async def query_notes(request: Request, body: QueryRequest = Body(...)):
    """Query the uploaded documents and get an AI-generated answer."""
    rag_engine = request.app.state.rag_engine
    chat_manager = request.app.state.chat_manager
    request_id = getattr(request.state, 'request_id', 'unknown')

    logger.info(f"[{request_id}] Query received: {body.question[:50]}...")

    if not rag_engine.chunks_metadata:
        logger.warning(f"[{request_id}] Query attempted with no documents uploaded")
        raise HTTPException(
            status_code=400,
            detail="No documents have been uploaded yet.",
        )

    start_time = time.time()

    # Ensure we have a session
    session_id = chat_manager.get_or_create_session(body.session_id)
    logger.info(f"[{request_id}] Using session: {session_id}")

    # Save user message to history
    try:
        chat_manager.add_message(session_id, "user", body.question)
    except Exception as e:
        logger.error(f"[{request_id}] Failed to save user message: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to save message to history")

    # Run the query (CPU-bound, offloaded to thread pool)
    try:
        result = await asyncio.to_thread(
            rag_engine.query, body.question, body.file_ids
        )
    except AssertionError as e:
        logger.error(f"[{request_id}] FAISS index mismatch: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Document vectors format mismatch. Please re-upload your files."
        )
    except ValueError as e:
        logger.error(f"[{request_id}] ValueError during query: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"[{request_id}] Unhandled error in query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Query processing failed. Please try again."
        )

    # Save assistant response to history
    try:
        chat_manager.add_message(session_id, "assistant", result["answer"])
    except Exception as e:
        logger.error(f"[{request_id}] Failed to save assistant message: {e}")
        # Don't raise here as query actually succeeded

    processing_time = time.time() - start_time
    logger.info(f"[{request_id}] Query completed in {processing_time:.2f}s")

    # Build sources list with validation
    sources = []
    try:
        for src in result.get("sources", []):
            sources.append({
                "file_id": src["file_id"],
                "page_number": src.get("page_number"),
                "content_snippet": src["content_snippet"],
                "relevance_score": float(src.get("relevance_score", 0.0)),
            })
    except Exception as e:
        logger.error(f"[{request_id}] Error processing sources: {e}")
        sources = []

    return QueryResponse(
        answer=result.get("answer", ""),
        sources=sources,
        metadata={
            "processing_time": processing_time,
            "model_used": getattr(rag_engine, 'model_name', 'unknown'),
            "intent": result.get("intent", "ask_question"),
            "request_id": request_id,
        },
        session_id=session_id,
    )


@router.post("/query/stream")
async def query_notes_stream(request: Request, body: QueryRequest = Body(...)):
    """
    Streaming query endpoint using Server-Sent Events (SSE).
    Returns tokens as they are generated with error handling.
    """
    rag_engine = request.app.state.rag_engine
    chat_manager = request.app.state.chat_manager
    request_id = getattr(request.state, 'request_id', 'unknown')

    logger.info(f"[{request_id}] Streaming query received: {body.question[:50]}...")

    if not rag_engine.chunks_metadata:
        logger.warning(f"[{request_id}] Streaming query with no documents")
        raise HTTPException(
            status_code=400,
            detail="No documents have been uploaded yet.",
        )

    session_id = chat_manager.get_or_create_session(body.session_id)
    
    try:
        chat_manager.add_message(session_id, "user", body.question)
    except Exception as e:
        logger.error(f"[{request_id}] Failed to save user message: {e}")

    async def event_generator():
        """Generate SSE events with proper error handling."""
        full_response = ""
        try:
            # Check if streaming is available
            if not hasattr(rag_engine, 'query_stream'):
                logger.warning(f"[{request_id}] Streaming not available, falling back to regular query")
                result = await asyncio.to_thread(
                    rag_engine.query, body.question, body.file_ids
                )
                full_response = result.get("answer", "")
                yield f"data: {json.dumps({'token': full_response, 'done': True, 'session_id': session_id})}\n\n"
            else:
                async for token in rag_engine.query_stream(body.question, body.file_ids):
                    full_response += token
                    data = json.dumps({"token": token, "done": False})
                    yield f"data: {data}\n\n"

                # Save complete response to history
                try:
                    chat_manager.add_message(session_id, "assistant", full_response)
                except Exception as e:
                    logger.error(f"[{request_id}] Failed to save streamed response: {e}")

                # Send completion event
                done_data = json.dumps({
                    "token": "",
                    "done": True,
                    "session_id": session_id,
                })
                yield f"data: {done_data}\n\n"

        except asyncio.CancelledError:
            logger.info(f"[{request_id}] Streaming cancelled by client")
        except Exception as e:
            logger.error(f"[{request_id}] Streaming error: {e}", exc_info=True)
            error_msg = "Stream processing failed. Please try again."
            error_data = json.dumps({
                "token": f"\n\n[Error: {error_msg}]",
                "done": True,
                "error": True,
            })
            yield f"data: {error_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
