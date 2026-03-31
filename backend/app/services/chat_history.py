"""
Chat History Manager.
In-memory storage for chat sessions and messages.
"""

import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class ChatMessage:
    """A single chat message."""

    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
        }


class ChatSession:
    """A chat session containing a list of messages."""

    def __init__(self, session_id: str, title: str = "New Chat"):
        self.session_id = session_id
        self.title = title
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.messages: List[ChatMessage] = []

    def add_message(self, role: str, content: str) -> ChatMessage:
        msg = ChatMessage(role=role, content=content)
        self.messages.append(msg)

        # Auto-title from first user message
        if self.title == "New Chat" and role == "user":
            self.title = content[:50] + ("..." if len(content) > 50 else "")

        return msg

    def to_summary(self) -> dict:
        return {
            "session_id": self.session_id,
            "title": self.title,
            "created_at": self.created_at,
            "message_count": len(self.messages),
        }

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "messages": [m.to_dict() for m in self.messages],
        }


class ChatHistoryManager:
    """Manages in-memory chat sessions."""

    def __init__(self):
        self.sessions: Dict[str, ChatSession] = {}

    def create_session(self, title: str = "New Chat") -> str:
        """Create a new chat session and return its ID."""
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = ChatSession(
            session_id=session_id, title=title
        )
        logger.info(f"Created chat session: {session_id}")
        return session_id

    def add_message(
        self, session_id: str, role: str, content: str
    ) -> Optional[ChatMessage]:
        """Add a message to an existing session."""
        session = self.sessions.get(session_id)
        if not session:
            logger.warning(f"Session not found: {session_id}")
            return None
        return session.add_message(role=role, content=content)

    def get_history(self, session_id: str) -> Optional[dict]:
        """Get full message history for a session."""
        session = self.sessions.get(session_id)
        if not session:
            return None
        return session.to_dict()

    def list_sessions(self) -> List[dict]:
        """Return summaries of all sessions, newest first."""
        sessions = sorted(
            self.sessions.values(),
            key=lambda s: s.created_at,
            reverse=True,
        )
        return [s.to_summary() for s in sessions]

    def delete_session(self, session_id: str) -> bool:
        """Delete a session by ID."""
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Deleted chat session: {session_id}")
            return True
        return False

    def get_or_create_session(self, session_id: Optional[str] = None) -> str:
        """Get existing session or create a new one."""
        if session_id and session_id in self.sessions:
            return session_id
        return self.create_session()
