"""
Pydantic models for API request/response schemas with validation.
"""

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
import uuid


# ============================================================
# Upload Models
# ============================================================

class UploadResponse(BaseModel):
    success: bool
    file_id: str
    message: str


class FileInfo(BaseModel):
    file_id: str
    filename: str
    status: str
    chunk_count: int


class StatusResponse(BaseModel):
    status: str
    progress: Optional[float] = Field(None, ge=0, le=100)


# ============================================================
# Query Models
# ============================================================

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    file_ids: Optional[List[str]] = None
    session_id: Optional[str] = None
    
    @field_validator('question')
    @classmethod
    def validate_question(cls, v: str) -> str:
        """Validate question has meaningful content."""
        if not v.strip():
            raise ValueError('Question cannot be empty or whitespace only')
        return v.strip()
    
    @field_validator('file_ids')
    @classmethod
    def validate_file_ids(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Validate file IDs are valid UUIDs."""
        if v is None:
            return v
        for file_id in v:
            try:
                uuid.UUID(file_id)
            except ValueError:
                raise ValueError(f'Invalid file ID format: {file_id}')
        return v
    
    @field_validator('session_id')
    @classmethod
    def validate_session_id(cls, v: Optional[str]) -> Optional[str]:
        """Validate session ID is valid UUID if provided."""
        if v is None:
            return v
        try:
            uuid.UUID(v)
            return v
        except ValueError:
            raise ValueError(f'Invalid session ID format: {v}')


class SourceInfo(BaseModel):
    file_id: str
    page_number: Optional[int] = None
    content_snippet: str = Field(..., min_length=1)
    relevance_score: float = Field(..., ge=0.0, le=1.0)


class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceInfo]
    metadata: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None


# ============================================================
# Chat Models
# ============================================================

class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: List[Dict[str, Any]]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ChatSession(BaseModel):
    session_id: str
    created_at: Optional[str] = None


class CreateSessionResponse(BaseModel):
    session_id: str


# ============================================================
# Auth Models
# ============================================================

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LoginRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    api_key: Optional[str] = None
    
    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v: Optional[str]) -> Optional[str]:
        """API key must be at least 20 characters."""
        if v and len(v) < 20:
            raise ValueError("API key must be at least 20 characters")
        return v


# ============================================================
# Error Models
# ============================================================

class ErrorResponse(BaseModel):
    detail: str
    status_code: int
    error_id: Optional[str] = None
    timestamp: Optional[str] = None
    metadata: Dict[str, Any]
    session_id: Optional[str] = None


# ============================================================
# Chat History Models
# ============================================================

class ChatMessageModel(BaseModel):
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: str


class ChatSession(BaseModel):
    session_id: str
    title: str
    created_at: str
    message_count: int


class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: List[ChatMessageModel]


class CreateSessionResponse(BaseModel):
    session_id: str


# ============================================================
# Health Models
# ============================================================

class HealthResponse(BaseModel):
    status: str
    embedding_model: str
    llm_model: str
    document_count: int
    total_chunks: int
