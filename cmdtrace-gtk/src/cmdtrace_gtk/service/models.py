"""
CmdTrace 세션 데이터 모델

Claude Code 및 OpenCode 세션 데이터를 위한 Pydantic 모델 정의
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class AgentType(Enum):
    """지원되는 에이전트 유형"""
    CLAUDE = "claude"
    OPENCODE = "opencode"


class MessageRole(Enum):
    """메시지 역할"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class FileChangeType(Enum):
    """파일 변경 유형"""
    CREATED = "created"
    MODIFIED = "modified"
    READ = "read"
    DELETED = "deleted"


class ToolCategory(Enum):
    """도구 카테고리"""
    FILE = "file"
    SEARCH = "search"
    EXECUTION = "execution"
    BROWSER = "browser"
    ANALYSIS = "analysis"
    WEB = "web"
    UNKNOWN = "unknown"

    @classmethod
    def from_tool_name(cls, tool_name: str) -> 'ToolCategory':
        """도구 이름으로부터 카테고리 결정"""
        name_lower = tool_name.lower()

        # 더 구체적인 키워드부터 먼저 확인
        if any(x in name_lower for x in ['grep', 'search', 'find']):
            return ToolCategory.SEARCH
        if any(x in name_lower for x in ['run', 'bash', 'execute', 'command']):
            return ToolCategory.EXECUTION
        if any(x in name_lower for x in ['browser', 'playwright', 'page']):
            return ToolCategory.BROWSER
        if any(x in name_lower for x in ['analyze', 'inspect', 'detect']):
            return ToolCategory.ANALYSIS
        if any(x in name_lower for x in ['web', 'fetch', 'http']):
            return ToolCategory.WEB
        if any(x in name_lower for x in ['read', 'write', 'edit', 'directory']):
            return ToolCategory.FILE
        # 'file'은 마지막에 확인 (다른 카테고리에 포함되지 않을 때만)
        if 'file' in name_lower:
            return ToolCategory.FILE

        return ToolCategory.UNKNOWN


@dataclass
class TokenUsage:
    """토큰 사용량 정보"""
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        """총 토큰 수"""
        return (
            self.input_tokens +
            self.output_tokens +
            self.cache_creation_input_tokens +
            self.cache_read_input_tokens
        )

    def __add__(self, other: 'TokenUsage') -> 'TokenUsage':
        """토큰 사용량 합산"""
        return TokenUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cache_creation_input_tokens=(
                self.cache_creation_input_tokens + other.cache_creation_input_tokens
            ),
            cache_read_input_tokens=(
                self.cache_read_input_tokens + other.cache_read_input_tokens
            )
        )

    @classmethod
    def zero(cls) -> 'TokenUsage':
        """0으로 초기화된 TokenUsage"""
        return cls()


@dataclass
class Message:
    """메시지 정보"""
    role: MessageRole
    content: str
    timestamp: datetime | None = None
    model_id: str | None = None
    agent_id: str | None = None
    is_tool_use: bool = False


@dataclass
class Session:
    """세션 정보"""
    id: str
    title: str
    project: str
    preview: str
    message_count: int
    last_activity: datetime
    first_timestamp: datetime | None = None
    project_folder: str | None = None
    file_name: str | None = None

    @property
    def duration(self) -> float | None:
        """세션 지속 시간 (초)"""
        if self.first_timestamp and self.last_activity:
            return (self.last_activity - self.first_timestamp).total_seconds()
        return None


@dataclass
class ToolCall:
    """도구 호출 정보"""
    id: str
    name: str
    timestamp: datetime | None = None
    input: dict[str, Any] | None = None


@dataclass
class ToolStatistics:
    """도구 사용 통계"""
    tool_name: str
    count: int
    category: ToolCategory


@dataclass
class HookEvent:
    """훅 이벤트 정보"""
    id: str
    timestamp: datetime
    hook_count: int
    hook_infos: list['HookEvent.HookInfo'] = field(default_factory=list)
    hook_errors: list[str] = field(default_factory=list)
    prevented_continuation: bool = False

    @dataclass
    class HookInfo:
        """훅 정보"""
        command: str


@dataclass
class ModelUsage:
    """모델 사용량 정보"""
    model: str
    message_count: int
    token_usage: TokenUsage


@dataclass
class FileChange:
    """파일 변경 정보"""
    id: str
    file_path: str
    change_type: FileChangeType
    timestamp: datetime | None = None
    line_count: int | None = None


@dataclass
class ErrorEvent:
    """오류 이벤트 정보"""
    id: str
    message: str
    timestamp: datetime | None = None
    tool_name: str | None = None
    count: int = 1


@dataclass
class SessionInsights:
    """세션 인사이트 정보"""
    session_id: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_statistics: list[ToolStatistics] = field(default_factory=list)
    hook_events: list[HookEvent] = field(default_factory=list)
    total_token_usage: TokenUsage = field(default_factory=TokenUsage)
    model_usage: list[ModelUsage] = field(default_factory=list)
    total_duration_ms: int = 0
    generated_at: datetime = field(default_factory=datetime.now)
    file_changes: list[FileChange] = field(default_factory=list)
    error_events: list[ErrorEvent] = field(default_factory=list)

    @classmethod
    def empty(cls) -> 'SessionInsights':
        """빈 SessionInsights 생성"""
        return cls(session_id="")


@dataclass
class SessionFilter:
    """세션 필터 조건"""
    query: str = ""
    project: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    min_messages: int = 0
    agent_type: AgentType | None = None

    def matches(self, session: Session) -> bool:
        """세션이 필터 조건과 일치하는지 확인"""
        # 텍스트 검색
        if self.query:
            query_lower = self.query.lower()
            text = f"{session.title} {session.project} {session.preview}".lower()
            if query_lower not in text:
                return False

        # 프로젝트 필터
        if self.project and self.project.lower() not in session.project.lower():
            return False

        # 날짜 필터
        if self.date_from and session.last_activity < self.date_from:
            return False
        if self.date_to and session.last_activity > self.date_to:
            return False

        # 메시지 수 필터
        if session.message_count < self.min_messages:
            return False

        return True
