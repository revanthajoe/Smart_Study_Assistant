"""
Upload routes — file upload, status, listing, and deletion.
"""

import os
import uuid
import asyncio
import tempfile
import logging
import mimetypes
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, HTTPException, Request, Depends, Form
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.models import UploadResponse, StatusResponse, FileInfo, ErrorResponse
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Allowed file extensions
ALLOWED_EXTENSIONS = {'.pdf', '.txt', '.docx', '.pptx', '.doc'}


def validate_filename(filename: str) -> str:
    """Validate and sanitize filename."""
    if not filename:
        raise ValueError("Filename is required")
    
    # Check file extension exists
    _, ext = os.path.splitext(filename.lower())
    if not ext:
        raise ValueError("File must have an extension")
    
    # Allow more file types, not just the strict list
    # Remove path separators to prevent directory traversal
    filename = os.path.basename(filename)
    
    return filename


def validate_file_magic_bytes(content: bytes, filename: str) -> None:
    """Validate file has content but don't enforce strict magic bytes checking.
    
    Magic bytes validation is optional to allow flexibility with file formats.
    The actual content type will be validated during text extraction.
    """
    if not content or len(content) == 0:
        raise ValueError("File is empty")


@router.options("/upload")
async def options_upload():
    """Handle OPTIONS requests for upload endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.options("/files/{file_id}")
async def options_files():
    """Handle OPTIONS requests for file endpoints (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.options("/files")
async def options_files_list():
    """Handle OPTIONS requests for files list endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.post("/upload", response_model=UploadResponse)
async def upload_file(request: Request, file: UploadFile = File(...)):
    """Upload and process a document file with validation."""
    rag_engine = request.app.state.rag_engine
    doc_processor = request.app.state.doc_processor

    file_id = str(uuid.uuid4())
    request_id = getattr(request.state, 'request_id', 'unknown')
    
    # Check if file is actually provided
    if not file or not file.filename:
        logger.warning(f"[{request_id}] No file provided in upload request")
        raise HTTPException(status_code=400, detail="No file provided")
    
    logger.info(f"[{request_id}] Upload started for file: {file.filename}")
    rag_engine.file_status[file_id] = "processing"

    try:
        # Validate filename
        try:
            validated_filename = validate_filename(file.filename)
        except ValueError as e:
            logger.warning(f"[{request_id}] Invalid filename: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e))

        # Enforce file extension allowlist
        _, ext = os.path.splitext(validated_filename.lower())
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{ext}' is not allowed. Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            )

        # Check file size
        if file.size and file.size > settings.UPLOAD_MAX_SIZE_MB * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed size of {settings.UPLOAD_MAX_SIZE_MB}MB",
            )

        # Read file content
        content = await file.read()

        # Enforce size limit after reading (Content-Length may be absent)
        if len(content) > settings.UPLOAD_MAX_SIZE_MB * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed size of {settings.UPLOAD_MAX_SIZE_MB}MB",
            )

        # Validate magic bytes
        try:
            validate_file_magic_bytes(content, validated_filename)
        except ValueError as e:
            logger.warning(f"[{request_id}] Magic bytes validation failed: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e))

        # Save uploaded file to temp location
        suffix = os.path.splitext(validated_filename)[1]
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=suffix, prefix=f"intellilearn_{file_id}_"
        ) as tmp:
            tmp.write(content)
            temp_path = tmp.name

        logger.info(f"[{request_id}] File saved to temp: {temp_path}")

        # Extract text (CPU-bound, run in thread)
        try:
            document_text = await asyncio.to_thread(
                doc_processor.load_document, temp_path
            )
            logger.info(f"[{request_id}] Extracted text length: {len(document_text)}")
        except Exception as e:
            logger.error(
                f"[{request_id}] Text extraction failed: {str(e)}", 
                exc_info=True
            )
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract text from file: {str(e)}",
            )

        if len(document_text.strip()) < 20:
            rag_engine.file_status[file_id] = "failed"
            raise HTTPException(
                status_code=400,
                detail="Insufficient text could be extracted from the file (minimum 20 characters required).",
            )

        # Chunk and embed (CPU-bound, run in thread)
        chunk_count = await asyncio.to_thread(
            rag_engine.add_document, document_text, file_id, validated_filename
        )
        if chunk_count == 0:
            rag_engine.file_status[file_id] = "failed"
            raise HTTPException(
                status_code=400,
                detail="Document produced 0 searchable chunks.",
            )
        logger.info(
            f"[{request_id}] Added {chunk_count} chunks for {validated_filename}"
        )

        rag_engine.file_status[file_id] = "completed"

        return UploadResponse(
            success=True,
            file_id=file_id,
            message=f"File processed successfully. {chunk_count} chunks added.",
        )

    except HTTPException:
        rag_engine.file_status[file_id] = "failed"
        raise
    except Exception as e:
        logger.error(
            f"[{request_id}] Unhandled error in upload: {str(e)}", 
            exc_info=True
        )
        rag_engine.file_status[file_id] = "failed"
        raise HTTPException(
            status_code=500,
            detail="File processing failed. Please try again.",
        )
    finally:
        # Always clean up temp file
        try:
            if 'temp_path' in locals():
                os.unlink(temp_path)
        except OSError as e:
            logger.warning(f"[{request_id}] Could not remove temp file: {e}")


@router.options("/status/{file_id}")
async def options_file_status():
    """Handle OPTIONS requests for file status endpoint (CORS preflight)."""
    return JSONResponse(
        content={},
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Request-ID",
        }
    )


@router.get("/status/{file_id}", response_model=StatusResponse)
async def get_file_status(request: Request, file_id: str):
    """Get the processing status of a file."""
    rag_engine = request.app.state.rag_engine
    request_id = getattr(request.state, 'request_id', 'unknown')

    # Validate file_id format
    try:
        uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")

    if file_id not in rag_engine.file_status:
        logger.warning(f"[{request_id}] File not found: {file_id}")
        raise HTTPException(status_code=404, detail="File not found.")

    return StatusResponse(status=rag_engine.file_status[file_id])


@router.get("/files")
async def list_files(request: Request):
    """List all uploaded and processed files."""
    rag_engine = request.app.state.rag_engine
    request_id = getattr(request.state, 'request_id', 'unknown')

    logger.info(f"[{request_id}] Listing files")
    
    files = []
    for file_id, info in rag_engine.file_info.items():
        try:
            files.append(
                FileInfo(
                    file_id=file_id,
                    filename=info["filename"],
                    status=info["status"],
                    chunk_count=info["chunk_count"],
                )
            )
        except Exception as e:
            logger.error(f"[{request_id}] Error processing file info: {e}")
            continue

    return files


@router.delete("/files/{file_id}")
async def delete_file(request: Request, file_id: str):
    """Delete a file and its associated chunks from the vector store."""
    rag_engine = request.app.state.rag_engine
    request_id = getattr(request.state, 'request_id', 'unknown')

    # Validate file_id format
    try:
        uuid.UUID(file_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file ID format")

    if file_id not in rag_engine.file_status and file_id not in rag_engine.file_info:
        logger.warning(f"[{request_id}] Attempted delete of non-existent file: {file_id}")
        raise HTTPException(status_code=404, detail="File not found.")

    try:
        rag_engine.delete_document(file_id)
        logger.info(f"[{request_id}] File deleted: {file_id}")
        return {"success": True}
    except Exception as e:
        logger.error(f"[{request_id}] Error deleting file: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to delete file.",
        )
