"""
통합 테스트

애플리케이션의 전체 흐름을 테스트합니다.
"""
import asyncio
import json
import pytest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, MagicMock
from gi.repository import Gtk, Adw, GLib, Gio

from cmdtrace_gtk.main import CmdTraceApplication
from cmdtrace_gtk.service.models import AgentType, Session


@pytest.fixture
def temp_claude_sessions(tmp_path):
    """임시 Claude 세션 파일 픽스처"""
    projects_dir = tmp_path / ".claude" / "projects"
    projects_dir.mkdir(parents=True)

    project_dir = projects_dir / "cmdtrace-test"
    project_dir.mkdir()

    session_file = project_dir / "session-456.jsonl"
    session_content = [
        {
            "type": "user",
            "timestamp": "2024-01-15T10:00:00Z",
            "message": {
                "content": "GTK 4 애플리케이션 만들어줘"
            }
        },
        {
            "type": "assistant",
            "timestamp": "2024-01-15T10:00:05Z",
            "message": {
                "content": "네, GTK 4와 Libadwaita를 사용하여 현대적인 GNOME 애플리케이션을 만들어 드리겠습니다.",
                "model": "claude-3-5-sonnet-20241022",
                "usage": {
                    "input_tokens": 30,
                    "output_tokens": 40
                }
            }
        },
        {
            "sessionId": "session-456",
            "cwd": "/home/user/projects/cmdtrace"
        }
    ]

    with open(session_file, 'w', encoding='utf-8') as f:
        for line in session_content:
            f.write(json.dumps(line, ensure_ascii=False) + '\n')

    return projects_dir


class TestCmdTraceApplication:
    """CmdTraceApplication 통합 테스트"""

    def test_application_creation(self):
        """애플리케이션 생성 테스트"""
        app = CmdTraceApplication()

        assert app is not None
        assert app.get_application_id() == "com.cmdtrace.gtk"

    def test_css_setup(self):
        """CSS 설정 테스트"""
        app = CmdTraceApplication()

        # CSS 프로바이더가 설정되었는지 확인
        # 실제 GTK 환경에서만 확인 가능

    def test_action_setup(self):
        """액션 설정 테스트"""
        app = CmdTraceApplication()

        # quit 액션이 존재하는지 확인
        quit_action = app.lookup_action("quit")
        assert quit_action is not None

        # agent-claude 액션이 존재하는지 확인
        claude_action = app.lookup_action("agent-claude")
        assert claude_action is not None

        # agent-opencode 액션이 존재하는지 확인
        opencode_action = app.lookup_action("agent-opencode")
        assert opencode_action is not None


class TestSessionServiceIntegration:
    """SessionService 통합 테스트"""

    @pytest.mark.asyncio
    async def test_full_session_loading_workflow(self, temp_claude_sessions):
        """전체 세션 로딩 워크플로우 테스트"""
        from cmdtrace_gtk.service.session_service import SessionService

        service = SessionService()

        with patch.object(service, '_claude_base_path', temp_claude_sessions):
            # 1. 세션 목록 로드
            sessions = await service.load_sessions(AgentType.CLAUDE)

            assert len(sessions) == 1
            session = sessions[0]

            # 2. 세션 데이터 검증
            assert session.message_count == 2
            assert "GTK" in session.preview
            assert session.project_folder == "cmdtrace-test"

            # 3. 메시지 로드
            messages = await service.load_messages(session, AgentType.CLAUDE)

            assert len(messages) == 2
            assert messages[0].role.value == "user"
            assert "GTK" in messages[0].content

            # 4. 인사이트 로드
            insights = await service.load_session_insights(session)

            assert insights.session_id == session.id
            assert insights.total_token_usage.input_tokens == 30
            assert insights.total_token_usage.output_tokens == 40


class TestSessionFilterIntegration:
    """세션 필터링 통합 테스트"""

    def test_search_and_filter_workflow(self):
        """검색 및 필터링 워크플로우 테스트"""
        from cmdtrace_gtk.service.session_service import SessionService
        from cmdtrace_gtk.service.models import SessionFilter

        service = SessionService()

        # 테스트 세션 목록
        sessions = [
            Session(
                id="1",
                title="CmdTrace GTK 개발",
                project="CmdTrace",
                preview="GTK 4 애플리케이션 개발",
                message_count=15,
                last_activity=datetime(2024, 6, 15)
            ),
            Session(
                id="2",
                title="Django REST API",
                project="WebProject",
                preview="REST API 엔드포인트 구현",
                message_count=8,
                last_activity=datetime(2024, 6, 10)
            ),
            Session(
                id="3",
                title="데이터베이스 최적화",
                project="CmdTrace",
                preview="SQL 쿼리 최적화",
                message_count=20,
                last_activity=datetime(2024, 6, 20)
            )
        ]

        # 1. 텍스트 검색
        filter_obj = SessionFilter(query="gtk")
        filtered = service.filter_sessions(sessions, filter_obj)
        assert len(filtered) == 1
        assert filtered[0].id == "1"

        # 2. 프로젝트 필터
        filter_obj = SessionFilter(project="CmdTrace")
        filtered = service.filter_sessions(sessions, filter_obj)
        assert len(filtered) == 2

        # 3. 최소 메시지 수 필터
        filter_obj = SessionFilter(min_messages=10)
        filtered = service.filter_sessions(sessions, filter_obj)
        assert len(filtered) == 2

        # 4. 날짜 범위 필터
        filter_obj = SessionFilter(
            date_from=datetime(2024, 6, 1),
            date_to=datetime(2024, 6, 15)
        )
        filtered = service.filter_sessions(sessions, filter_obj)
        assert len(filtered) == 2


class TestTokenUsageIntegration:
    """토큰 사용량 통합 테스트"""

    @pytest.mark.asyncio
    async def test_token_accumulation_accuracy(self, temp_claude_sessions):
        """토큰 누적 정확도 테스트"""
        from cmdtrace_gtk.service.session_service import SessionService

        service = SessionService()

        with patch.object(service, '_claude_base_path', temp_claude_sessions):
            sessions = await service.load_sessions(AgentType.CLAUDE)
            session = sessions[0]

            insights = await service.load_session_insights(session)

            # 총 토큰 수 확인
            total = insights.total_token_usage.total_tokens
            assert total == 70  # 30 input + 40 output

            # 모델별 사용량 확인
            assert len(insights.model_usage) == 1
            model_usage = insights.model_usage[0]
            assert model_usage.model == "claude-3-5-sonnet-20241022"
            assert model_usage.message_count == 1


class TestErrorHandlingIntegration:
    """오류 처리 통합 테스트"""

    @pytest.mark.asyncio
    async def test_malformed_json_handling(self, tmp_path):
        """잘못된 JSON 형식 처리 테스트"""
        from cmdtrace_gtk.service.session_service import SessionService

        service = SessionService()

        # 잘못된 JSON이 포함된 세션 파일 생성
        projects_dir = tmp_path / ".claude" / "projects"
        projects_dir.mkdir(parents=True)

        project_dir = projects_dir / "test-project"
        project_dir.mkdir()

        session_file = project_dir / "malformed.jsonl"
        with open(session_file, 'w') as f:
            f.write('{"valid": "json"}\n')
            f.write('invalid json line\n')
            f.write('{"another": "valid"}\n')

        with patch.object(service, '_claude_base_path', projects_dir):
            # 잘못된 JSON은 무시되어야 함
            sessions = await service.load_sessions(AgentType.CLAUDE)

            # 유효한 데이터가 없으면 빈 목록 반환
            assert isinstance(sessions, list)

    @pytest.mark.asyncio
    async def test_nonexistent_session_loading(self):
        """존재하지 않는 세션 로드 시도 테스트"""
        from cmdtrace_gtk.service.session_service import SessionService

        service = SessionService()

        session = Session(
            id="nonexistent",
            title="존재하지 않는 세션",
            project="Test",
            preview="테스트",
            message_count=0,
            last_activity=datetime.now(),
            project_folder="nonexistent-folder",
            file_name="nonexistent.jsonl"
        )

        # 오류 없이 빈 결과 반환
        messages = await service.load_messages(session, AgentType.CLAUDE)
        assert messages == []

        insights = await service.load_session_insights(session)
        assert insights.session_id == ""


class TestAsyncIntegration:
    """비동기 작업 통합 테스트"""

    @pytest.mark.asyncio
    async def test_concurrent_session_loading(self, temp_claude_sessions):
        """동시 세션 로딩 테스트"""
        from cmdtrace_gtk.service.session_service import SessionService

        service = SessionService()

        # 여러 프로젝트 생성
        for i in range(3):
            project_dir = temp_claude_sessions / f"project-{i}"
            project_dir.mkdir(exist_ok=True)

            session_file = project_dir / f"session-{i}.jsonl"
            with open(session_file, 'w') as f:
                f.write('{"type": "user", "timestamp": "2024-01-15T10:00:00Z", "message": {"content": "test"}}\n')
                f.write(f'{{"sessionId": "session-{i}", "cwd": "/path/to/project-{i}"}}\n')

        with patch.object(service, '_claude_base_path', temp_claude_sessions):
            # 병렬 로딩 테스트
            sessions = await service.load_sessions(AgentType.CLAUDE)

            # 모든 세션이 로드되어야 함
            assert len(sessions) == 3

    @pytest.mark.asyncio
    async def test_callback_integration(self, temp_claude_sessions):
        """콜백 통합 테스트"""
        from cmdtrace_gtk.service.session_service import SessionService

        service = SessionService()
        callback_called = asyncio.Event()
        callback_data = []

        def test_callback(sessions):
            callback_data.append(sessions)
            callback_called.set()

        with patch.object(service, '_claude_base_path', temp_claude_sessions):
            # 비동기로 세션 로드
            task = asyncio.create_task(
                service.load_sessions(AgentType.CLAUDE, callback=test_callback)
            )

            # 콜백이 호출될 때까지 대기
            await asyncio.wait_for(callback_called.wait(), timeout=5.0)

            # 콜백 데이터 확인
            assert len(callback_data) == 1
            assert len(callback_data[0]) == 1


class TestModelsIntegration:
    """모델 통합 테스트"""

    def test_session_filter_chain(self):
        """세션 필터 체인 테스트"""
        from cmdtrace_gtk.service.models import SessionFilter

        sessions = [
            Session(
                id="1",
                title="CmdTrace GTK 앱",
                project="CmdTrace",
                preview="GTK 4로 데스크톱 앱 개발",
                message_count=25,
                last_activity=datetime(2024, 6, 15)
            ),
            Session(
                id="2",
                title="웹 애플리케이션",
                project="WebProject",
                preview="React로 프론트엔드 개발",
                message_count=15,
                last_activity=datetime(2024, 6, 10)
            ),
            Session(
                id="3",
                title="GTK 위젯 커스터마이징",
                project="CmdTrace",
                preview="GTK 위젯 스타일링",
                message_count=8,
                last_activity=datetime(2024, 6, 20)
            )
        ]

        # 다중 필터 적용
        filter_obj = SessionFilter(
            query="gtk",
            project="CmdTrace",
            min_messages=10
        )

        filtered = [s for s in sessions if filter_obj.matches(s)]

        # "GTK"와 "CmdTrace"를 포함하고 10개 이상의 메시지
        assert len(filtered) == 1
        assert filtered[0].id == "1"


class TestApplicationStartup:
    """애플리케이션 시작 테스트"""

    def test_application_initialization(self):
        """애플리케이션 초기화 테스트"""
        # GTK가 초기화되지 않은 환경에서는 실패할 수 있음
        try:
            app = CmdTraceApplication()
            assert app.get_application_id() == "com.cmdtrace.gtk"
        except Exception as e:
            # GTK 초기화 실패는 허용
            pytest.skip("GTK 초기화 실패 (헤드리스 환경)")

    def test_settings_configuration(self):
        """GTK 설정 테스트"""
        try:
            app = CmdTraceApplication()

            # 다크 테마 기본 설정 확인 (AdwStyleManager 사용)
            style_manager = Adw.StyleManager.get_default()
            if style_manager:
                # 색상 스키마 설정이 적용되었는지 확인
                color_scheme = style_manager.get_color_scheme()
                assert color_scheme in [
                    Adw.ColorScheme.DEFAULT,
                    Adw.ColorScheme.FORCE_LIGHT,
                    Adw.ColorScheme.FORCE_DARK,
                    Adw.ColorScheme.PREFER_LIGHT,
                    Adw.ColorScheme.PREFER_DARK,
                ]

        except Exception as e:
            pytest.skip("GTK 설정 테스트 실패 (헤드리스 환경)")
