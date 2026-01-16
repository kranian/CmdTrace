"""
CmdTrace 서비스 모듈

Claude Code 및 OpenCode 세션 데이터를 로드하고 관리하는 서비스 제공
"""
from .models import (
    AgentType,
    ErrorEvent,
    FileChange,
    FileChangeType,
    HookEvent,
    Message,
    MessageRole,
    ModelUsage,
    Session,
    SessionFilter,
    SessionInsights,
    TokenUsage,
    ToolCall,
    ToolCategory,
    ToolStatistics,
)
from .session_service import SessionService, get_session_service

__all__ = [
    # Models
    "AgentType",
    "MessageRole",
    "FileChangeType",
    "ToolCategory",
    "TokenUsage",
    "Message",
    "Session",
    "ToolCall",
    "ToolStatistics",
    "HookEvent",
    "ModelUsage",
    "FileChange",
    "ErrorEvent",
    "SessionInsights",
    "SessionFilter",
    # Service
    "SessionService",
    "get_session_service",
]


__version__ = "0.1.0"
