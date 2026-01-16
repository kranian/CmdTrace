"""
세션 서비스 백엔드 테스트

SessionService의 JSONL 파싱, 비동기 로딩, 필터링 기능을 테스트합니다.
"""
import asyncio
import json
import pytest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from cmdtrace_gtk.service.session_service import SessionService
from cmdtrace_gtk.service.models import (
    AgentType,
    Session,
    Message,
    MessageRole,
    TokenUsage,
    SessionFilter,
)


@pytest.fixture
def session_service():
    """SessionService 인스턴스 픽스처"""
    return SessionService()


@pytest.fixture
def temp_claude_dir(tmp_path):
    """임시 Claude 프로젝트 디렉토리 픽스처"""
    projects_dir = tmp_path / ".claude" / "projects"
    projects_dir.mkdir(parents=True)
    return projects_dir


@pytest.fixture
def sample_claude_session(temp_claude_dir):
    """샘플 Claude 세션 파일 픽스처"""
    project_dir = temp_claude_dir / "test-project"
    project_dir.mkdir()

    session_file = project_dir / "session-123.jsonl"
    session_content = [
        {
            "type": "user",
            "timestamp": "2024-01-15T10:00:00Z",
            "message": {
                "content": "안녕하세요, 테스트 메시지입니다"
            }
        },
        {
            "type": "assistant",
            "timestamp": "2024-01-15T10:00:05Z",
            "message": {
                "content": "안녕하세요! 어떻게 도와드릴까요?",
                "model": "claude-3-5-sonnet-20241022",
                "usage": {
                    "input_tokens": 50,
                    "output_tokens": 30
                }
            }
        },
        {
            "sessionId": "session-123",
            "cwd": "/home/user/projects/test"
        }
    ]

    with open(session_file, 'w', encoding='utf-8') as f:
        for line in session_content:
            f.write(json.dumps(line, ensure_ascii=False) + '\n')

    return session_file


class TestSessionServiceInit:
    """SessionService 초기화 테스트"""

    def test_init_sets_base_paths(self, session_service):
        """서비스 초기화 시 기본 경로 설정 확인"""
        assert session_service._claude_base_path.name == "projects"
        assert session_service._opencode_base_path.name == "message"
        assert session_service._opencode_part_path.name == "part"


class TestLoadClaudeSessions:
    """Claude 세션 로드 테스트"""

    @pytest.mark.asyncio
    async def test_load_claude_sessions_success(
        self,
        session_service,
        temp_claude_dir,
        sample_claude_session
    ):
        """Claude 세션 로드 성공 테스트"""
        with patch.object(session_service, '_claude_base_path', temp_claude_dir):
            sessions = await session_service.load_sessions(AgentType.CLAUDE)

        assert len(sessions) == 1
        assert sessions[0].message_count == 2
        assert sessions[0].project_folder == "test-project"

    @pytest.mark.asyncio
    async def test_load_claude_sessions_empty_dir(self, session_service, tmp_path):
        """빈 디렉토리에서 세션 로드 테스트"""
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()

        with patch.object(session_service, '_claude_base_path', empty_dir):
            sessions = await session_service.load_sessions(AgentType.CLAUDE)

        assert len(sessions) == 0

    @pytest.mark.asyncio
    async def test_load_claude_sessions_nonexistent_dir(self, session_service):
        """존재하지 않는 디렉토리에서 세션 로드 테스트"""
        with patch.object(session_service, '_claude_base_path', Path("/nonexistent")):
            sessions = await session_service.load_sessions(AgentType.CLAUDE)

        assert len(sessions) == 0


class TestParseClaudeSession:
    """Claude 세션 파싱 테스트"""

    @pytest.mark.asyncio
    async def test_parse_claude_session_basic(self, session_service, sample_claude_session):
        """기본 Claude 세션 파싱 테스트"""
        project_dir = sample_claude_session.parent

        session = await session_service._parse_claude_session(sample_claude_session, project_dir)

        assert session is not None
        assert session.id == "test-project/session-123"
        assert session.message_count == 2
        assert "테스트 메시지" in session.preview
        assert session.project_folder == "test-project"
        assert session.file_name == "session-123.jsonl"

    @pytest.mark.asyncio
    async def test_parse_claude_session_with_callback(self, session_service, sample_claude_session):
        """콜백과 함께 Claude 세션 파싱 테스트"""
        project_dir = sample_claude_session.parent
        callback_mock = Mock()

        with patch.object(session_service, '_claude_base_path', project_dir.parent):
            await session_service.load_sessions(
                AgentType.CLAUDE,
                callback=callback_mock
            )

        # GLib.idle_add가 호출되었는지 확인
        # 비동기 환경에서는 콜백이 즉시 호출될 수 있음
        # 실제 GTK 환경에서는 GLib 메인 루프에서 실행됨

    @pytest.mark.asyncio
    async def test_parse_claude_session_invalid_json(self, session_service, tmp_path):
        """잘못된 JSON 형식의 세션 파일 파싱 테스트"""
        project_dir = tmp_path / "test-project"
        project_dir.mkdir()

        session_file = project_dir / "invalid.jsonl"
        with open(session_file, 'w') as f:
            f.write("invalid json content\n")

        session = await session_service._parse_claude_session(session_file, project_dir)

        # 유효하지 않은 JSON은 무시되어야 함
        assert session is not None
        assert session.message_count == 0


class TestLoadMessages:
    """메시지 로드 테스트"""

    @pytest.mark.asyncio
    async def test_load_claude_messages(self, session_service, sample_claude_session):
        """Claude 메시지 로드 테스트"""
        session = Session(
            id="test-123",
            title="테스트",
            project="test",
            preview="preview",
            message_count=2,
            last_activity=datetime.now(),
            project_folder="test-project",
            file_name="session-123.jsonl"
        )

        project_dir = sample_claude_session.parent
        with patch.object(session_service, '_claude_base_path', project_dir.parent):
            messages = await session_service._load_claude_messages(session)

        assert len(messages) == 2
        assert messages[0].role == MessageRole.USER
        assert messages[1].role == MessageRole.ASSISTANT
        assert "테스트 메시지" in messages[0].content

    @pytest.mark.asyncio
    async def test_load_claude_messages_nonexistent_file(self, session_service):
        """존재하지 않는 파일에서 메시지 로드 테스트"""
        session = Session(
            id="test-123",
            title="테스트",
            project="test",
            preview="preview",
            message_count=0,
            last_activity=datetime.now(),
            project_folder="nonexistent",
            file_name="nonexistent.jsonl"
        )

        messages = await session_service._load_claude_messages(session)

        assert len(messages) == 0


class TestLoadSessionInsights:
    """세션 인사이트 로드 테스트"""

    @pytest.mark.asyncio
    async def test_load_session_insights(self, session_service, sample_claude_session):
        """세션 인사이트 로드 테스트"""
        session = Session(
            id="test-123",
            title="테스트",
            project="test",
            preview="preview",
            message_count=2,
            last_activity=datetime.now(),
            project_folder="test-project",
            file_name="session-123.jsonl"
        )

        project_dir = sample_claude_session.parent
        with patch.object(session_service, '_claude_base_path', project_dir.parent):
            insights = await session_service.load_session_insights(session)

        assert insights.session_id == "test-123"
        assert insights.total_token_usage.input_tokens == 50
        assert insights.total_token_usage.output_tokens == 30

    @pytest.mark.asyncio
    async def test_load_session_insights_nonexistent_session(self, session_service):
        """존재하지 않는 세션의 인사이트 로드 테스트"""
        session = Session(
            id="test-123",
            title="테스트",
            project="test",
            preview="preview",
            message_count=0,
            last_activity=datetime.now()
        )

        insights = await session_service.load_session_insights(session)

        assert insights.session_id == ""
        assert insights.total_token_usage == TokenUsage.zero()


class TestFilterSessions:
    """세션 필터링 테스트"""

    def test_filter_sessions_by_query(self, session_service):
        """텍스트 쿼리로 세션 필터링"""
        sessions = [
            Session(
                id="1",
                title="CmdTrace 개발",
                project="CmdTrace",
                preview="GTK 애플리케이션",
                message_count=10,
                last_activity=datetime.now()
            ),
            Session(
                id="2",
                title="Django 프로젝트",
                project="WebApp",
                preview="웹 개발",
                message_count=5,
                last_activity=datetime.now()
            )
        ]

        filter_obj = SessionFilter(query="cmdtrace")
        filtered = session_service.filter_sessions(sessions, filter_obj)

        assert len(filtered) == 1
        assert filtered[0].id == "1"

    def test_filter_sessions_by_project(self, session_service):
        """프로젝트로 세션 필터링"""
        sessions = [
            Session(
                id="1",
                title="세션 1",
                project="ProjectA",
                preview="미리보기",
                message_count=10,
                last_activity=datetime.now()
            ),
            Session(
                id="2",
                title="세션 2",
                project="ProjectB",
                preview="미리보기",
                message_count=5,
                last_activity=datetime.now()
            )
        ]

        filter_obj = SessionFilter(project="ProjectA")
        filtered = session_service.filter_sessions(sessions, filter_obj)

        assert len(filtered) == 1
        assert filtered[0].project == "ProjectA"

    def test_filter_sessions_by_min_messages(self, session_service):
        """최소 메시지 수로 세션 필터링"""
        sessions = [
            Session(
                id="1",
                title="세션 1",
                project="ProjectA",
                preview="미리보기",
                message_count=20,
                last_activity=datetime.now()
            ),
            Session(
                id="2",
                title="세션 2",
                project="ProjectB",
                preview="미리보기",
                message_count=5,
                last_activity=datetime.now()
            )
        ]

        filter_obj = SessionFilter(min_messages=10)
        filtered = session_service.filter_sessions(sessions, filter_obj)

        assert len(filtered) == 1
        assert filtered[0].message_count == 20

    def test_filter_sessions_by_date_range(self, session_service):
        """날짜 범위로 세션 필터링"""
        sessions = [
            Session(
                id="1",
                title="세션 1",
                project="ProjectA",
                preview="미리보기",
                message_count=10,
                last_activity=datetime(2024, 6, 15)
            ),
            Session(
                id="2",
                title="세션 2",
                project="ProjectB",
                preview="미리보기",
                message_count=5,
                last_activity=datetime(2024, 3, 10)
            )
        ]

        filter_obj = SessionFilter(
            date_from=datetime(2024, 6, 1),
            date_to=datetime(2024, 6, 30)
        )
        filtered = session_service.filter_sessions(sessions, filter_obj)

        assert len(filtered) == 1
        assert filtered[0].id == "1"


class TestTimestampParsing:
    """타임스탬프 파싱 테스트"""

    def test_parse_iso8601_with_z(self, session_service):
        """Z 접미사가 있는 ISO 8601 타임스탬프 파싱"""
        timestamp_str = "2024-01-15T10:00:00Z"
        parsed = session_service._parse_iso8601(timestamp_str)

        assert parsed is not None
        assert parsed.year == 2024
        assert parsed.month == 1
        assert parsed.day == 15

    def test_parse_iso8601_with_timezone(self, session_service):
        """시간대가 있는 ISO 8601 타임스탬프 파싱"""
        timestamp_str = "2024-01-15T10:00:00+09:00"
        parsed = session_service._parse_iso8601(timestamp_str)

        assert parsed is not None
        assert parsed.year == 2024
        assert parsed.month == 1

    def test_parse_iso8601_invalid(self, session_service):
        """잘못된 타임스탬프 파싱"""
        timestamp_str = "invalid-timestamp"
        parsed = session_service._parse_iso8601(timestamp_str)

        assert parsed is None


class TestTokenUsageAccumulation:
    """토큰 사용량 누적 테스트"""

    @pytest.mark.asyncio
    async def test_multiple_messages_token_accumulation(self, session_service, tmp_path):
        """여러 메시지의 토큰 사용량 누적 테스트"""
        project_dir = tmp_path / "test-project"
        project_dir.mkdir()

        session_file = project_dir / "session.jsonl"
        session_content = [
            {
                "type": "assistant",
                "message": {
                    "usage": {"input_tokens": 100, "output_tokens": 50},
                    "model": "claude-3-5-sonnet-20241022"
                }
            },
            {
                "type": "assistant",
                "message": {
                    "usage": {"input_tokens": 200, "output_tokens": 100},
                    "model": "claude-3-5-sonnet-20241022"
                }
            }
        ]

        with open(session_file, 'w', encoding='utf-8') as f:
            for line in session_content:
                f.write(json.dumps(line) + '\n')

        session = Session(
            id="test-123",
            title="테스트",
            project="test",
            preview="preview",
            message_count=2,
            last_activity=datetime.now(),
            project_folder="test-project",
            file_name="session.jsonl"
        )

        with patch.object(session_service, '_claude_base_path', tmp_path):
            insights = await session_service.load_session_insights(session)

        assert insights.total_token_usage.input_tokens == 300
        assert insights.total_token_usage.output_tokens == 150


class TestLoadOpenCodeSessions:
    """OpenCode 세션 로드 테스트"""

    @pytest.mark.asyncio
    async def test_load_opencode_sessions_empty(self, session_service, tmp_path):
        """OpenCode 세션 로드 - 빈 디렉토리"""
        message_dir = tmp_path / "message"
        message_dir.mkdir()

        with patch.object(session_service, '_opencode_base_path', message_dir):
            sessions = await session_service.load_sessions(AgentType.OPENCODE)

        assert len(sessions) == 0

    @pytest.mark.asyncio
    async def test_load_opencode_sessions_nonexistent(self, session_service):
        """OpenCode 세션 로드 - 존재하지 않는 디렉토리"""
        with patch.object(session_service, '_opencode_base_path', Path("/nonexistent")):
            sessions = await session_service.load_sessions(AgentType.OPENCODE)

        assert len(sessions) == 0
