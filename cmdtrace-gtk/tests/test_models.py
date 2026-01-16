"""
데이터 모델 유닛 테스트

Session, Message, TokenUsage 등의 데이터 모델을 테스트합니다.
"""
import pytest
from datetime import datetime
from cmdtrace_gtk.service.models import (
    AgentType,
    MessageRole,
    FileChangeType,
    ToolCategory,
    TokenUsage,
    Message,
    Session,
    ToolCall,
    ToolStatistics,
    SessionInsights,
    FileChange,
    ErrorEvent,
    SessionFilter,
)


class TestAgentType:
    """AgentType Enum 테스트"""

    def test_claude_value(self):
        """Claude 에이전트 타입 값 확인"""
        assert AgentType.CLAUDE.value == "claude"

    def test_opencode_value(self):
        """OpenCode 에이전트 타입 값 확인"""
        assert AgentType.OPENCODE.value == "opencode"


class TestMessageRole:
    """MessageRole Enum 테스트"""

    def test_user_value(self):
        """사용자 역할 값 확인"""
        assert MessageRole.USER.value == "user"

    def test_assistant_value(self):
        """어시스턴트 역할 값 확인"""
        assert MessageRole.ASSISTANT.value == "assistant"

    def test_system_value(self):
        """시스템 역할 값 확인"""
        assert MessageRole.SYSTEM.value == "system"


class TestFileChangeType:
    """FileChangeType Enum 테스트"""

    def test_created_value(self):
        """파일 생성 타입 값 확인"""
        assert FileChangeType.CREATED.value == "created"

    def test_modified_value(self):
        """파일 수정 타입 값 확인"""
        assert FileChangeType.MODIFIED.value == "modified"

    def test_read_value(self):
        """파일 읽기 타입 값 확인"""
        assert FileChangeType.READ.value == "read"


class TestToolCategory:
    """ToolCategory Enum 및 메서드 테스트"""

    def test_from_tool_name_file(self):
        """파일 관련 도구 이름으로 카테고리 결정"""
        assert ToolCategory.from_tool_name("read_file") == ToolCategory.FILE
        assert ToolCategory.from_tool_name("write_file") == ToolCategory.FILE
        assert ToolCategory.from_tool_name("edit_file") == ToolCategory.FILE

    def test_from_tool_name_search(self):
        """검색 관련 도구 이름으로 카테고리 결정"""
        assert ToolCategory.from_tool_name("grep") == ToolCategory.SEARCH
        assert ToolCategory.from_tool_name("search_files") == ToolCategory.SEARCH

    def test_from_tool_name_execution(self):
        """실행 관련 도구 이름으로 카테고리 결정"""
        assert ToolCategory.from_tool_name("bash") == ToolCategory.EXECUTION
        assert ToolCategory.from_tool_name("run_command") == ToolCategory.EXECUTION

    def test_from_tool_name_browser(self):
        """브라우저 관련 도구 이름으로 카테고리 결정"""
        assert ToolCategory.from_tool_name("browser_navigate") == ToolCategory.BROWSER
        assert ToolCategory.from_tool_name("playwright_click") == ToolCategory.BROWSER

    def test_from_tool_name_unknown(self):
        """알 수 없는 도구 이름으로 UNKNOWN 카테고리 반환"""
        assert ToolCategory.from_tool_name("unknown_tool") == ToolCategory.UNKNOWN


class TestTokenUsage:
    """TokenUsage 데이터클래스 테스트"""

    def test_total_tokens_calculation(self):
        """총 토큰 수 계산"""
        usage = TokenUsage(
            input_tokens=100,
            output_tokens=50,
            cache_creation_input_tokens=10,
            cache_read_input_tokens=5
        )
        assert usage.total_tokens == 165

    def test_addition_operator(self):
        """토큰 사용량 합산 연산자"""
        usage1 = TokenUsage(input_tokens=100, output_tokens=50)
        usage2 = TokenUsage(input_tokens=50, output_tokens=30)
        result = usage1 + usage2

        assert result.input_tokens == 150
        assert result.output_tokens == 80

    def test_zero_classmethod(self):
        """zero 클래스 메서드로 0으로 초기화된 TokenUsage 생성"""
        usage = TokenUsage.zero()
        assert usage.input_tokens == 0
        assert usage.output_tokens == 0
        assert usage.cache_creation_input_tokens == 0
        assert usage.cache_read_input_tokens == 0


class TestMessage:
    """Message 데이터클래스 테스트"""

    def test_message_creation(self):
        """메시지 생성"""
        timestamp = datetime.now()
        message = Message(
            role=MessageRole.USER,
            content="테스트 메시지",
            timestamp=timestamp,
            model_id="claude-3-5-sonnet-20241022",
            agent_id="agent123"
        )

        assert message.role == MessageRole.USER
        assert message.content == "테스트 메시지"
        assert message.timestamp == timestamp
        assert message.model_id == "claude-3-5-sonnet-20241022"
        assert message.agent_id == "agent123"
        assert message.is_tool_use is False

    def test_message_with_optional_fields(self):
        """선택적 필드 없이 메시지 생성"""
        message = Message(
            role=MessageRole.ASSISTANT,
            content="어시스턴트 응답"
        )

        assert message.role == MessageRole.ASSISTANT
        assert message.content == "어시스턴트 응답"
        assert message.timestamp is None
        assert message.model_id is None
        assert message.agent_id is None
        assert message.is_tool_use is False


class TestSession:
    """Session 데이터클래스 테스트"""

    def test_session_creation(self):
        """세션 생성"""
        now = datetime.now()
        session = Session(
            id="session-123",
            title="테스트 세션",
            project="CmdTrace",
            preview="세션 미리보기",
            message_count=10,
            last_activity=now,
            first_timestamp=now,
            project_folder="/home/user/projects/cmdtrace",
            file_name="session.jsonl"
        )

        assert session.id == "session-123"
        assert session.title == "테스트 세션"
        assert session.project == "CmdTrace"
        assert session.message_count == 10

    def test_duration_property(self):
        """세션 지속 시간 계산"""
        first = datetime(2024, 1, 1, 10, 0, 0)
        last = datetime(2024, 1, 1, 11, 30, 0)

        session = Session(
            id="session-123",
            title="테스트 세션",
            project="CmdTrace",
            preview="세션 미리보기",
            message_count=10,
            last_activity=last,
            first_timestamp=first
        )

        # 1시간 30분 = 5400초
        assert session.duration == 5400.0

    def test_duration_without_first_timestamp(self):
        """첫 타임스탬프가 없는 경우 지속 시간은 None"""
        session = Session(
            id="session-123",
            title="테스트 세션",
            project="CmdTrace",
            preview="세션 미리보기",
            message_count=10,
            last_activity=datetime.now()
        )

        assert session.duration is None


class TestToolCall:
    """ToolCall 데이터클래스 테스트"""

    def test_tool_call_creation(self):
        """도구 호출 생성"""
        timestamp = datetime.now()
        tool_call = ToolCall(
            id="tool-123",
            name="read_file",
            timestamp=timestamp,
            input={"file_path": "/path/to/file.txt"}
        )

        assert tool_call.id == "tool-123"
        assert tool_call.name == "read_file"
        assert tool_call.timestamp == timestamp
        assert tool_call.input == {"file_path": "/path/to/file.txt"}


class TestToolStatistics:
    """ToolStatistics 데이터클래스 테스트"""

    def test_tool_statistics_creation(self):
        """도구 통계 생성"""
        stats = ToolStatistics(
            tool_name="read_file",
            count=10,
            category=ToolCategory.FILE
        )

        assert stats.tool_name == "read_file"
        assert stats.count == 10
        assert stats.category == ToolCategory.FILE


class TestSessionInsights:
    """SessionInsights 데이터클래스 테스트"""

    def test_session_insights_creation(self):
        """세션 인사이트 생성"""
        insights = SessionInsights(
            session_id="session-123",
            tool_calls=[],
            tool_statistics=[],
            total_token_usage=TokenUsage(input_tokens=100, output_tokens=50)
        )

        assert insights.session_id == "session-123"
        assert insights.total_token_usage.total_tokens == 150

    def test_empty_classmethod(self):
        """empty 클래스 메서드로 빈 SessionInsights 생성"""
        insights = SessionInsights.empty()

        assert insights.session_id == ""
        assert insights.tool_calls == []
        assert insights.tool_statistics == []
        assert insights.hook_events == []
        assert insights.total_token_usage == TokenUsage.zero()


class TestFileChange:
    """FileChange 데이터클래스 테스트"""

    def test_file_change_creation(self):
        """파일 변경 생성"""
        timestamp = datetime.now()
        file_change = FileChange(
            id="change-123",
            file_path="/path/to/file.txt",
            change_type=FileChangeType.MODIFIED,
            timestamp=timestamp,
            line_count=100
        )

        assert file_change.id == "change-123"
        assert file_change.file_path == "/path/to/file.txt"
        assert file_change.change_type == FileChangeType.MODIFIED
        assert file_change.line_count == 100


class TestErrorEvent:
    """ErrorEvent 데이터클래스 테스트"""

    def test_error_event_creation(self):
        """오류 이벤트 생성"""
        timestamp = datetime.now()
        error_event = ErrorEvent(
            id="error-123",
            message="파일을 찾을 수 없음",
            timestamp=timestamp,
            tool_name="read_file",
            count=2
        )

        assert error_event.id == "error-123"
        assert error_event.message == "파일을 찾을 수 없음"
        assert error_event.tool_name == "read_file"
        assert error_event.count == 2


class TestSessionFilter:
    """SessionFilter 데이터클래스 테스트"""

    def test_matches_by_query(self):
        """텍스트 검색으로 세션 일치 확인"""
        filter_obj = SessionFilter(query="cmdtrace")

        session = Session(
            id="session-123",
            title="CmdTrace 프로젝트",
            project="CmdTrace",
            preview="CmdTrace 개발",
            message_count=10,
            last_activity=datetime.now()
        )

        assert filter_obj.matches(session) is True

    def test_matches_by_project(self):
        """프로젝트 필터로 세션 일치 확인"""
        filter_obj = SessionFilter(project="CmdTrace")

        session = Session(
            id="session-123",
            title="테스트 세션",
            project="CmdTrace",
            preview="미리보기",
            message_count=10,
            last_activity=datetime.now()
        )

        assert filter_obj.matches(session) is True

    def test_matches_by_date_range(self):
        """날짜 범위 필터로 세션 일치 확인"""
        date_from = datetime(2024, 1, 1)
        date_to = datetime(2024, 12, 31)

        filter_obj = SessionFilter(date_from=date_from, date_to=date_to)

        session = Session(
            id="session-123",
            title="테스트 세션",
            project="TestProject",
            preview="미리보기",
            message_count=10,
            last_activity=datetime(2024, 6, 15)
        )

        assert filter_obj.matches(session) is True

    def test_matches_by_min_messages(self):
        """최소 메시지 수 필터로 세션 일치 확인"""
        filter_obj = SessionFilter(min_messages=5)

        session = Session(
            id="session-123",
            title="테스트 세션",
            project="TestProject",
            preview="미리보기",
            message_count=10,
            last_activity=datetime.now()
        )

        assert filter_obj.matches(session) is True

    def test_does_not_match_query(self):
        """텍스트 검색으로 세션 불일치 확인"""
        filter_obj = SessionFilter(query="django")

        session = Session(
            id="session-123",
            title="CmdTrace 프로젝트",
            project="CmdTrace",
            preview="CmdTrace 개발",
            message_count=10,
            last_activity=datetime.now()
        )

        assert filter_obj.matches(session) is False

    def test_does_not_match_min_messages(self):
        """최소 메시지 수 필터로 세션 불일치 확인"""
        filter_obj = SessionFilter(min_messages=20)

        session = Session(
            id="session-123",
            title="테스트 세션",
            project="TestProject",
            preview="미리보기",
            message_count=10,
            last_activity=datetime.now()
        )

        assert filter_obj.matches(session) is False
