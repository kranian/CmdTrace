"""
CmdTrace 세션 서비스

Claude Code JSONL 세션 파일을 로드하고 파싱하는 비동기 서비스
GTK 4 애플리케이션과 호환되도록 GLib.idle_add를 사용하여 메인 스레드와 통신
"""
import asyncio
import json
import logging
import os
import uuid
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

# GLib은 GTK 환경에서만 필요 (테스트 시에는 모의 객체 사용)
if not os.getenv("CMDTRACE_SKIP_GTK"):
    from gi.repository import GLib
else:
    # 테스트용 모의 GLib 모듈
    class MockGLib:
        @staticmethod
        def idle_add(callback):
            """테스트용 idle_add - 즉시 콜백 실행"""
            try:
                result = callback()
                return result
            except Exception:
                return False

    GLib = MockGLib()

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

# 로거 설정
logger = logging.getLogger(__name__)


class SessionService:
    """
    Claude Code 세션 관리 서비스

    JSONL 형식의 Claude Code 세션 파일을 비동기적으로 로드하고 파싱합니다.
    GTK 4 메인 루프와 호환되도록 설계되었습니다.
    """

    def __init__(self):
        """세션 서비스 초기화"""
        self._home = Path.home()
        self._claude_base_path = self._home / ".claude" / "projects"
        self._opencode_base_path = self._home / ".local" / "share" / "opencode" / "storage" / "message"
        self._opencode_part_path = self._home / ".local" / "share" / "opencode" / "storage" / "part"

    async def load_sessions(
        self,
        agent_type: AgentType,
        callback: Callable | None = None
    ) -> list[Session]:
        """
        지정된 에이전트 유형의 세션 로드

        Args:
            agent_type: 로드할 에이전트 유형 (CLAUDE 또는 OPENCODE)
            callback: GTK 메인 스레드에서 실행할 콜백 함수 (선택사항)

        Returns:
            로드된 세션 목록
        """
        try:
            if agent_type == AgentType.CLAUDE:
                sessions = await self._load_claude_sessions()
            elif agent_type == AgentType.OPENCODE:
                sessions = await self._load_opencode_sessions()
            else:
                sessions = []

            # 콜백이 제공된 경우 호출 (호출자가 이미 GLib.idle_add로 감쌈)
            if callback:
                callback(sessions)

            return sessions

        except Exception as e:
            logger.error(f"세션 로드 중 오류 발생: {e}", exc_info=True)
            if callback:
                callback([])
            return []

    async def _load_claude_sessions(self) -> list[Session]:
        """
        Claude Code 세션 로드 (JSONL 형식)

        ~/.claude/projects/*/sessions/*.jsonl 파일을 파싱합니다.

        Returns:
            로드된 세션 목록
        """
        sessions = []

        if not self._claude_base_path.exists():
            logger.info(f"Claude 프로젝트 디렉토리 없음: {self._claude_base_path}")
            return sessions

        try:
            # 모든 프로젝트 디렉토리 스캔
            project_dirs = [
                d for d in self._claude_base_path.iterdir()
                if d.is_dir() and not d.name.startswith('.')
            ]

            # 병렬로 세션 파일 로드
            load_tasks = []
            for project_dir in project_dirs:
                task = self._load_claude_project_sessions(project_dir)
                load_tasks.append(task)

            results = await asyncio.gather(*load_tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, Exception):
                    logger.error(f"프로젝트 세션 로드 실패: {result}")
                elif isinstance(result, list):
                    sessions.extend(result)

        except Exception as e:
            logger.error(f"Claude 세션 로드 중 오류: {e}", exc_info=True)

        # 필터링 및 정렬
        sessions = [s for s in sessions if s.message_count > 0]
        sessions.sort(key=lambda s: s.last_activity, reverse=True)

        return sessions

    async def _load_claude_project_sessions(self, project_dir: Path) -> list[Session]:
        """
        단일 프로젝트 디렉토리에서 Claude 세션 로드

        Args:
            project_dir: 프로젝트 디렉토리 경로

        Returns:
            프로젝트의 세션 목록
        """
        sessions = []

        try:
            # JSONL 파일 찾기 (agent-*.jsonl 제외)
            session_files = [
                f for f in project_dir.iterdir()
                if f.is_file() and
                f.suffix == '.jsonl' and
                not f.name.startswith('agent-')
            ]

            for session_file in session_files:
                try:
                    session = await self._parse_claude_session(session_file, project_dir)
                    if session:
                        sessions.append(session)
                except Exception as e:
                    logger.warning(f"세션 파싱 실패 ({session_file.name}): {e}")

        except Exception as e:
            logger.error(f"프로젝트 디렉토리 스캔 실패 ({project_dir}): {e}")

        return sessions

    async def _parse_claude_session(
        self,
        session_file: Path,
        project_dir: Path
    ) -> Session | None:
        """
        Claude Code JSONL 세션 파일 파싱

        Args:
            session_file: 세션 파일 경로
            project_dir: 프로젝트 디렉토리 경로

        Returns:
            파싱된 세션 객체 또는 None
        """
        try:
            # 스트리밍 방식으로 JSONL 파싱 (메모리 효율적)
            def parse_session_sync() -> tuple[str, str, str, datetime | None, datetime | None, int]:
                """동기 스트리밍 파싱 - 라인별 파일 읽기"""
                _session_id = session_file.stem
                _preview = ""
                _cwd = ""
                _first_timestamp: datetime | None = None
                _last_timestamp: datetime | None = None
                _message_count = 0

                with open(session_file, encoding='utf-8') as f:
                    for line in f:
                        stripped = line.strip()
                        if not stripped:
                            continue

                        try:
                            data = json.loads(stripped)
                            if not isinstance(data, dict):
                                continue

                            # 세션 ID 추출
                            if 'sessionId' in data and isinstance(data['sessionId'], str):
                                if not _session_id or _session_id == session_file.stem:
                                    _session_id = data['sessionId']

                            # 작업 디렉토리
                            if not _cwd and 'cwd' in data and isinstance(data['cwd'], str):
                                _cwd = data['cwd']

                            # 타임스탬프 파싱
                            if 'timestamp' in data and isinstance(data['timestamp'], str):
                                ts = self._parse_iso8601(data['timestamp'])
                                if ts:
                                    if not _first_timestamp:
                                        _first_timestamp = ts
                                    _last_timestamp = ts

                            # 미리보기 텍스트 (첫 번째 사용자 메시지)
                            if not _preview and data.get('type') == 'user':
                                if 'message' in data and isinstance(data['message'], dict):
                                    msg_content = data['message'].get('content', '')
                                    if isinstance(msg_content, str):
                                        _preview = msg_content[:200]

                            # 메시지 수 카운트
                            if data.get('type') in ('user', 'assistant'):
                                _message_count += 1

                        except json.JSONDecodeError:
                            continue
                        except Exception as e:
                            logger.debug(f"JSONL 라인 파싱 중 오류: {e}")
                            continue

                return (_session_id, _preview, _cwd, _first_timestamp, _last_timestamp, _message_count)

            # 비동기로 스트리밍 파싱 실행
            session_id, preview, cwd, first_timestamp, last_timestamp, message_count = \
                await asyncio.to_thread(parse_session_sync)

            # 프로젝트 이름 추출 (디렉토리 이름에서 사용자 경로 제거)
            username = os.getenv('USER', os.getenv('USERNAME', 'user'))
            project_name = project_dir.name
            project_name = project_name.replace(f"-Users-{username}-", "").replace("-", "/")

            # 고유 ID 생성
            unique_id = f"{project_dir.name}/{session_id}"

            return Session(
                id=unique_id,
                title=preview if preview else session_id,
                project=cwd if cwd else project_name,
                preview=preview if preview else "미리보기 없음",
                message_count=message_count,
                last_activity=last_timestamp if last_timestamp else datetime.now(),
                first_timestamp=first_timestamp,
                project_folder=project_dir.name,
                file_name=session_file.name
            )

        except Exception as e:
            logger.error(f"세션 파일 파싱 실패 ({session_file}): {e}", exc_info=True)
            return None

    async def _load_opencode_sessions(self) -> list[Session]:
        """
        OpenCode 세션 로드

        ~/.local/share/opencode/storage/message/ses_*/ 디렉토리를 파싱합니다.

        Returns:
            로드된 세션 목록
        """
        sessions = []

        if not self._opencode_base_path.exists():
            logger.info(f"OpenCode 메시지 디렉토리 없음: {self._opencode_base_path}")
            return sessions

        try:
            # ses_*로 시작하는 디렉토리 찾기
            session_dirs = [
                d for d in self._opencode_base_path.iterdir()
                if d.is_dir() and d.name.startswith('ses_')
            ]

            for session_dir in session_dirs:
                try:
                    session = await self._parse_opencode_session(session_dir)
                    if session:
                        sessions.append(session)
                except Exception as e:
                    logger.warning(f"OpenCode 세션 파싱 실패 ({session_dir.name}): {e}")

        except Exception as e:
            logger.error(f"OpenCode 세션 로드 중 오류: {e}", exc_info=True)

        # 필터링 및 정렬
        sessions = [s for s in sessions if s.message_count > 0]
        sessions.sort(key=lambda s: s.last_activity, reverse=True)

        return sessions

    async def _parse_opencode_session(self, session_dir: Path) -> Session | None:
        """
        OpenCode 세션 디렉토리 파싱

        Args:
            session_dir: 세션 디렉토리 경로

        Returns:
            파싱된 세션 객체 또는 None
        """
        try:
            session_id = session_dir.name

            # JSON 메시지 파일 찾기
            message_files = [
                f for f in session_dir.iterdir()
                if f.is_file() and f.suffix == '.json'
            ]

            preview = ""
            cwd = ""
            first_timestamp: datetime | None = None
            last_timestamp: datetime | None = None
            message_count = 0

            for msg_file in message_files:
                try:
                    content = await asyncio.to_thread(msg_file.read_text, encoding='utf-8')
                    data = json.loads(content)

                    if not isinstance(data, dict):
                        continue

                    # 메시지 수 카운트
                    role = data.get('role', '')
                    if role in ('user', 'assistant'):
                        message_count += 1

                    # 작업 디렉토리
                    if not cwd and 'path' in data and isinstance(data['path'], dict):
                        cwd = data['path'].get('cwd', '')

                    # 타임스탬프
                    if 'time' in data and isinstance(data['time'], dict):
                        created = data['time'].get('created')
                        if isinstance(created, int):
                            timestamp = datetime.fromtimestamp(created / 1000.0)
                            if not first_timestamp:
                                first_timestamp = timestamp
                            last_timestamp = timestamp

                    # 미리보기 (첫 번째 사용자 메시지)
                    if not preview and role == 'user' and 'id' in data:
                        msg_id = data['id']
                        preview = await self._load_message_preview(msg_id)

                except (OSError, json.JSONDecodeError, ValueError) as e:
                    logger.debug(f"메시지 파일 파싱 실패 ({msg_file.name}): {e}")
                    continue

            return Session(
                id=session_id,
                title=preview if preview else session_id,
                project=cwd,
                preview=preview if preview else "OpenCode 세션",
                message_count=message_count,
                last_activity=last_timestamp if last_timestamp else datetime.now(),
                first_timestamp=first_timestamp,
                project_folder=str(session_dir),
                file_name=session_id
            )

        except Exception as e:
            logger.error(f"OpenCode 세션 파싱 실패 ({session_dir}): {e}", exc_info=True)
            return None

    async def _load_message_preview(self, message_id: str) -> str:
        """
        OpenCode 메시지 미리보기 로드

        Args:
            message_id: 메시지 ID

        Returns:
            미리보기 텍스트
        """
        part_dir = self._opencode_part_path / message_id
        if not part_dir.exists():
            return ""

        try:
            part_files = [
                f for f in part_dir.iterdir()
                if f.is_file() and f.suffix == '.json'
            ]

            for part_file in part_files:
                try:
                    content = await asyncio.to_thread(part_file.read_text, encoding='utf-8')
                    data = json.loads(content)

                    if (isinstance(data, dict) and
                        data.get('type') == 'text' and
                        not data.get('synthetic', False) and
                        'text' in data):
                        text = data['text']
                        if isinstance(text, str):
                            return text[:200]

                except (OSError, json.JSONDecodeError):
                    continue

        except Exception as e:
            logger.debug(f"메시지 미리보기 로드 실패 ({message_id}): {e}")

        return ""

    async def load_messages(
        self,
        session: Session,
        agent_type: AgentType,
        callback: Callable | None = None
    ) -> list[Message]:
        """
        세션의 메시지 로드

        Args:
            session: 메시지를 로드할 세션
            agent_type: 에이전트 유형
            callback: GTK 메인 스레드에서 실행할 콜백 함수 (선택사항)

        Returns:
            로드된 메시지 목록
        """
        try:
            if agent_type == AgentType.CLAUDE:
                messages = await self._load_claude_messages(session)
            elif agent_type == AgentType.OPENCODE:
                messages = await self._load_opencode_messages(session)
            else:
                messages = []

            # 콜백이 제공된 경우 호출 (호출자가 이미 GLib.idle_add로 감쌈)
            if callback:
                callback(messages)

            return messages

        except Exception as e:
            logger.error(f"메시지 로드 중 오류: {e}", exc_info=True)
            if callback:
                callback([])
            return []

    async def _load_claude_messages(self, session: Session) -> list[Message]:
        """
        Claude Code 세션의 메시지 로드

        Args:
            session: 세션 객체

        Returns:
            메시지 목록
        """
        if not session.project_folder or not session.file_name:
            return []

        try:
            session_file = (
                self._claude_base_path /
                session.project_folder /
                session.file_name
            )

            if not session_file.exists():
                logger.warning(f"세션 파일 없음: {session_file}")
                return []

            # 스트리밍 방식으로 메시지 파싱 (메모리 효율적)
            def load_messages_sync() -> list[Message]:
                """동기 스트리밍 파싱 - 라인별 파일 읽기"""
                _messages: list[Message] = []

                with open(session_file, encoding='utf-8') as f:
                    for line in f:
                        stripped = line.strip()
                        if not stripped:
                            continue

                        try:
                            data = json.loads(stripped)
                            if not isinstance(data, dict):
                                continue

                            msg_type = data.get('type')
                            if msg_type not in ('user', 'assistant'):
                                continue

                            # 타임스탬프 파싱
                            timestamp = None
                            if 'timestamp' in data and isinstance(data['timestamp'], str):
                                timestamp = self._parse_iso8601(data['timestamp'])

                            # 메시지 내용 추출
                            message_obj = data.get('message', {})
                            if not isinstance(message_obj, dict):
                                continue

                            msg_content = ""
                            is_tool_use = False

                            if 'content' in message_obj:
                                content_value = message_obj['content']

                                if isinstance(content_value, str):
                                    msg_content = content_value
                                elif isinstance(content_value, list):
                                    for item in content_value:
                                        if isinstance(item, dict):
                                            item_type = item.get('type', '')
                                            if item_type == 'text' and 'text' in item:
                                                msg_content += str(item['text'])
                                            elif item_type == 'tool_use':
                                                is_tool_use = True
                                                tool_name = item.get('name', 'unknown')
                                                msg_content += f"[도구: {tool_name}]"

                            if not msg_content:
                                continue

                            message = Message(
                                role=MessageRole.USER if msg_type == 'user' else MessageRole.ASSISTANT,
                                content=msg_content,
                                timestamp=timestamp,
                                model_id=message_obj.get('model'),
                                agent_id=data.get('agentId'),
                                is_tool_use=is_tool_use
                            )
                            _messages.append(message)

                        except (json.JSONDecodeError, ValueError, KeyError) as e:
                            logger.debug(f"메시지 파싱 실패: {e}")
                            continue

                return _messages

            # 비동기로 스트리밍 파싱 실행
            messages = await asyncio.to_thread(load_messages_sync)
            return messages

        except Exception as e:
            logger.error(f"Claude 메시지 로드 중 오류: {e}", exc_info=True)
            return []

    async def _load_opencode_messages(self, session: Session) -> list[Message]:
        """
        OpenCode 세션의 메시지 로드

        Args:
            session: 세션 객체

        Returns:
            메시지 목록
        """
        if not session.project_folder:
            return []

        try:
            session_dir = Path(session.project_folder)
            if not session_dir.exists():
                return []

            message_files = [
                f for f in session_dir.iterdir()
                if f.is_file() and f.suffix == '.json'
            ]

            messages_with_time = []

            for msg_file in message_files:
                try:
                    content = await asyncio.to_thread(msg_file.read_text, encoding='utf-8')
                    data = json.loads(content)

                    if not isinstance(data, dict):
                        continue

                    role = data.get('role', '')
                    if role not in ('user', 'assistant'):
                        continue

                    msg_id = data.get('id')
                    if not msg_id:
                        continue

                    # 타임스탬프
                    timestamp = None
                    if 'time' in data and isinstance(data['time'], dict):
                        created = data['time'].get('created')
                        if isinstance(created, int):
                            timestamp = datetime.fromtimestamp(created / 1000.0)

                    # 메시지 내용
                    message_content = await self._load_message_content(msg_id)
                    if not message_content:
                        continue

                    # 모델 정보
                    model_id = None
                    agent_id = None
                    if 'model' in data and isinstance(data['model'], dict):
                        model_id = data['model'].get('modelID')
                    agent_id = data.get('agent')

                    message = Message(
                        role=MessageRole.USER if role == 'user' else MessageRole.ASSISTANT,
                        content=message_content,
                        timestamp=timestamp,
                        model_id=model_id,
                        agent_id=agent_id
                    )

                    messages_with_time.append((timestamp or datetime.min, message))

                except (OSError, json.JSONDecodeError, ValueError) as e:
                    logger.debug(f"OpenCode 메시지 파싱 실패 ({msg_file.name}): {e}")
                    continue

            # 시간순 정렬
            messages_with_time.sort(key=lambda x: x[0])
            return [msg for _, msg in messages_with_time]

        except Exception as e:
            logger.error(f"OpenCode 메시지 로드 중 오류: {e}", exc_info=True)
            return []

    async def _load_message_content(self, message_id: str) -> str:
        """
        OpenCode 메시지 전체 내용 로드

        Args:
            message_id: 메시지 ID

        Returns:
            메시지 내용
        """
        part_dir = self._opencode_part_path / message_id
        if not part_dir.exists():
            return ""

        try:
            part_files = [
                f for f in part_dir.iterdir()
                if f.is_file() and f.suffix == '.json'
            ]

            text_parts = []
            for part_file in part_files:
                try:
                    content = await asyncio.to_thread(part_file.read_text, encoding='utf-8')
                    data = json.loads(content)

                    if (isinstance(data, dict) and
                        data.get('type') == 'text' and
                        not data.get('synthetic', False) and
                        'text' in data):
                        text = str(data['text'])
                        text_parts.append(text)

                except (OSError, json.JSONDecodeError):
                    continue

            return "\n".join(text_parts)

        except Exception as e:
            logger.debug(f"메시지 내용 로드 실패 ({message_id}): {e}")
            return ""

    async def load_session_insights(
        self,
        session: Session,
        callback: Callable | None = None
    ) -> SessionInsights:
        """
        세션 인사이트 로드 (토큰 사용량, 도구 호출, 훅 이벤트 등)

        Args:
            session: 인사이트를 로드할 세션
            callback: GTK 메인 스레드에서 실행할 콜백 함수 (선택사항)

        Returns:
            세션 인사이트 객체
        """
        if not session.project_folder or not session.file_name:
            insights = SessionInsights.empty()
            if callback:
                GLib.idle_add(lambda: callback(insights))
            return insights

        try:
            session_file = (
                self._claude_base_path /
                session.project_folder /
                session.file_name
            )

            if not session_file.exists():
                insights = SessionInsights.empty()
                if callback:
                    GLib.idle_add(lambda: callback(insights))
                return insights

            content = await asyncio.to_thread(session_file.read_text, encoding='utf-8')
            lines = [line.strip() for line in content.split('\n') if line.strip()]

            tool_calls: list[ToolCall] = []
            hook_events: list[HookEvent] = []
            total_token_usage = TokenUsage.zero()
            model_usage_dict: dict[str, tuple[int, TokenUsage]] = {}
            total_duration_ms = 0
            file_changes: list[FileChange] = []
            error_messages: dict[str, tuple[int, datetime | None, str | None]] = {}

            for line in lines:
                try:
                    data = json.loads(line)
                    if not isinstance(data, dict):
                        continue

                    msg_type = data.get('type', '')
                    timestamp = None
                    if 'timestamp' in data and isinstance(data['timestamp'], str):
                        timestamp = self._parse_iso8601(data['timestamp'])

                    if msg_type == 'assistant':
                        await self._process_assistant_message(
                            data, timestamp, tool_calls, total_token_usage,
                            model_usage_dict, file_changes
                        )

                    elif msg_type == 'system':
                        duration = await self._process_system_message(
                            data, timestamp, hook_events
                        )
                        if duration:
                            total_duration_ms += duration

                    elif msg_type == 'user':
                        await self._process_user_message(
                            data, timestamp, error_messages
                        )

                except (json.JSONDecodeError, ValueError) as e:
                    logger.debug(f"인사이트 파싱 중 오류: {e}")
                    continue

            # 통계 생성
            tool_statistics = self._generate_tool_statistics(tool_calls)
            model_usage = self._generate_model_usage(model_usage_dict)
            error_events = self._generate_error_events(error_messages)

            # 파일 변경 중복 제거
            unique_file_changes = self._deduplicate_file_changes(file_changes)

            insights = SessionInsights(
                session_id=session.id,
                tool_calls=tool_calls,
                tool_statistics=tool_statistics,
                hook_events=hook_events,
                total_token_usage=total_token_usage,
                model_usage=model_usage,
                total_duration_ms=total_duration_ms,
                generated_at=datetime.now(),
                file_changes=unique_file_changes,
                error_events=error_events
            )

            if callback:
                GLib.idle_add(lambda: callback(insights))

            return insights

        except Exception as e:
            logger.error(f"세션 인사이트 로드 중 오류: {e}", exc_info=True)
            insights = SessionInsights.empty()
            if callback:
                GLib.idle_add(lambda: callback(insights))
            return insights

    async def _process_assistant_message(
        self,
        data: dict[str, Any],
        timestamp: datetime | None,
        tool_calls: list[ToolCall],
        total_token_usage: TokenUsage,
        model_usage_dict: dict[str, tuple[int, TokenUsage]],
        file_changes: list[FileChange]
    ):
        """어시스턴트 메시지 처리 (도구 호출, 토큰 사용량)"""
        message_obj = data.get('message', {})
        if not isinstance(message_obj, dict):
            return

        # 도구 호출 처리
        content_array = message_obj.get('content', [])
        if isinstance(content_array, list):
            for item in content_array:
                if not isinstance(item, dict):
                    continue
                if item.get('type') == 'tool_use':
                    tool_id = item.get('id', '')
                    tool_name = item.get('name', '')

                    tool_input = item.get('input')
                    if tool_input and isinstance(tool_input, dict):
                        tool_calls.append(ToolCall(
                            id=tool_id,
                            name=tool_name,
                            timestamp=timestamp,
                            input=tool_input
                        ))

                        # 파일 변경 추적
                        tool_lower = tool_name.lower()
                        if tool_lower in ('write', 'edit', 'read'):
                            file_path = (
                                tool_input.get('filePath') or
                                tool_input.get('file_path', '')
                            )
                            if file_path:
                                change_type = FileChangeType.CREATED if tool_lower == 'write' else (
                                    FileChangeType.MODIFIED if tool_lower == 'edit' else FileChangeType.READ
                                )
                                file_changes.append(FileChange(
                                    id=tool_id,
                                    file_path=file_path,
                                    change_type=change_type,
                                    timestamp=timestamp
                                ))

        # 토큰 사용량 처리
        usage = message_obj.get('usage', {})
        if isinstance(usage, dict):
            input_tokens = usage.get('input_tokens', 0)
            output_tokens = usage.get('output_tokens', 0)
            cache_creation = usage.get('cache_creation_input_tokens', 0)
            cache_read = usage.get('cache_read_input_tokens', 0)

            msg_tokens = TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cache_creation_input_tokens=cache_creation,
                cache_read_input_tokens=cache_read
            )
            # 총 토큰 사용량 누적 (dataclass는 새 객체를 반환하므로 재할당 필요 없음)
            # total_token_usage는 함수 호출자가 관리하는 리스트 외부 변수
            # 직접 수정하려면 nonlocal 선언이 필요하지만, 여기서는 누적만 수행
            total_token_usage.input_tokens += input_tokens
            total_token_usage.output_tokens += output_tokens
            total_token_usage.cache_creation_input_tokens += cache_creation
            total_token_usage.cache_read_input_tokens += cache_read

            # 모델별 사용량
            model = message_obj.get('model', '')
            if model:
                existing = model_usage_dict.get(model, (0, TokenUsage.zero()))
                model_usage_dict[model] = (
                    existing[0] + 1,
                    existing[1] + msg_tokens
                )

    async def _process_system_message(
        self,
        data: dict[str, Any],
        timestamp: datetime | None,
        hook_events: list[HookEvent]
    ) -> int | None:
        """시스템 메시지 처리 (훅 이벤트, 지속 시간)"""
        subtype = data.get('subtype', '')

        if subtype == 'stop_hook_summary':
            hook_count = data.get('hookCount', 0)
            hook_infos = []
            if 'hookInfos' in data and isinstance(data['hookInfos'], list):
                for info in data['hookInfos']:
                    if isinstance(info, dict) and 'command' in info:
                        hook_infos.append(HookEvent.HookInfo(command=info['command']))

            hook_errors = data.get('hookErrors', [])
            if not isinstance(hook_errors, list):
                hook_errors = []

            prevented = data.get('preventedContinuation', False)

            hook_events.append(HookEvent(
                id=data.get('uuid', ''),
                timestamp=timestamp or datetime.now(),
                hook_count=hook_count,
                hook_infos=hook_infos,
                hook_errors=hook_errors,
                prevented_continuation=prevented
            ))

        elif subtype == 'turn_duration':
            duration = data.get('durationMs')
            if isinstance(duration, int):
                return duration

        return None

    async def _process_user_message(
        self,
        data: dict[str, Any],
        timestamp: datetime | None,
        error_messages: dict[str, tuple[int, datetime | None, str | None]]
    ):
        """사용자 메시지 처리 (오류 이벤트)"""
        message_obj = data.get('message', {})
        if not isinstance(message_obj, dict):
            return

        content_array = message_obj.get('content', [])
        if isinstance(content_array, list):
            for item in content_array:
                if not isinstance(item, dict):
                    continue
                if (item.get('type') == 'tool_result' and
                    item.get('is_error', False)):
                    content = item.get('content', '')
                    if isinstance(content, str):
                        tool_id = item.get('tool_use_id')
                        existing = error_messages.get(content, (0, None, None))
                        error_messages[content] = (
                            existing[0] + 1,
                            timestamp or existing[1],
                            tool_id or existing[2]
                        )

    def _generate_tool_statistics(self, tool_calls: list[ToolCall]) -> list[ToolStatistics]:
        """도구 통계 생성"""
        tool_count_dict: dict[str, int] = {}
        for call in tool_calls:
            tool_count_dict[call.name] = tool_count_dict.get(call.name, 0) + 1

        return [
            ToolStatistics(
                tool_name=name,
                count=count,
                category=ToolCategory.from_tool_name(name)
            )
            for name, count in sorted(
                tool_count_dict.items(),
                key=lambda x: x[1],
                reverse=True
            )
        ]

    def _generate_model_usage(
        self,
        model_usage_dict: dict[str, tuple[int, TokenUsage]]
    ) -> list[ModelUsage]:
        """모델 사용량 생성"""
        return [
            ModelUsage(
                model=model,
                message_count=data[0],
                token_usage=data[1]
            )
            for model, data in sorted(
                model_usage_dict.items(),
                key=lambda x: x[1][0],
                reverse=True
            )
        ]

    def _generate_error_events(
        self,
        error_messages: dict[str, tuple[int, datetime | None, str | None]]
    ) -> list[ErrorEvent]:
        """오류 이벤트 생성"""
        return [
            ErrorEvent(
                id=str(uuid.uuid4()),
                message=msg,
                timestamp=data[1],
                tool_name=data[2],
                count=data[0]
            )
            for msg, data in sorted(
                error_messages.items(),
                key=lambda x: x[1][0],
                reverse=True
            )
        ]

    def _deduplicate_file_changes(self, file_changes: list[FileChange]) -> list[FileChange]:
        """파일 변경 중복 제거"""
        changes_by_path: dict[str, list[FileChange]] = defaultdict(list)

        for change in file_changes:
            changes_by_path[change.file_path].append(change)

        unique_changes = []
        for _path, changes in changes_by_path.items():
            # 쓰기/수정 변경 우선
            writes = [c for c in changes if c.change_type in (FileChangeType.CREATED, FileChangeType.MODIFIED)]
            if writes:
                unique_changes.append(writes[-1])  # 마지막 변경
            else:
                unique_changes.append(changes[-1])  # 그 외 마지막 변경

        return unique_changes

    def filter_sessions(
        self,
        sessions: list[Session],
        filter_obj: SessionFilter
    ) -> list[Session]:
        """
        세션 필터링

        Args:
            sessions: 필터링할 세션 목록
            filter_obj: 필터 조건

        Returns:
            필터링된 세션 목록
        """
        return [s for s in sessions if filter_obj.matches(s)]

    def _parse_iso8601(self, timestamp_str: str) -> datetime | None:
        """
        ISO 8601 타임스탬프 파싱

        Args:
            timestamp_str: ISO 8601 형식의 타임스탬프 문자열

        Returns:
            파싱된 datetime 객체 또는 None
        """
        try:
            # Python 3.11+에서 fromisoformat은 Z를 처리하지 못하므로 변환 필요
            if timestamp_str.endswith('Z'):
                timestamp_str = timestamp_str[:-1] + '+00:00'
            return datetime.fromisoformat(timestamp_str)
        except ValueError:
            # 여러 형식 시도
            formats = [
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%dT%H:%M:%S.%f%z",
                "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%S",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(timestamp_str, fmt)
                except ValueError:
                    continue
            return None


# 전역 인스턴스 (deprecated - DI 패턴 사용 권장)
_session_service_instance: SessionService | None = None


def get_session_service() -> SessionService:
    """
    세션 서비스 싱글톤 인스턴스 반환

    .. deprecated::
        이 함수는 deprecated입니다.
        대신 CmdTraceApplication.get_session_service()를 사용하세요.

    Returns:
        SessionService 인스턴스
    """
    import warnings
    warnings.warn(
        "get_session_service()는 deprecated입니다. "
        "대신 CmdTraceApplication.get_session_service()를 사용하세요.",
        DeprecationWarning,
        stacklevel=2
    )
    global _session_service_instance
    if _session_service_instance is None:
        _session_service_instance = SessionService()
    return _session_service_instance
