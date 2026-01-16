"""
CmdTrace GTK 4 세션 상세 뷰

선택된 세션의 메시지 내용을 표시하는 상세 뷰 컴포넌트
"""
import logging
from datetime import datetime, timezone

from gi.repository import Adw, GLib, GObject, Gtk, Pango

from ..service.models import AgentType, Message, MessageRole, Session

logger = logging.getLogger(__name__)


class SessionDetailView(Gtk.Box):
    """
    세션 상세 뷰

    세션 헤더와 메시지 목록을 표시합니다.
    """

    __gtype_name__ = "SessionDetailView"
    __gsignals__ = {
        "back-requested": (GObject.SIGNAL_RUN_FIRST, None, ()),
        "error-occurred": (GObject.SIGNAL_RUN_FIRST, None, (str,)),
    }

    def __init__(self):
        """세션 상세 뷰 초기화"""
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self._session_service = None  # 지연 초기화 (DI 패턴)
        self._current_session: Session | None = None
        self._current_agent_type = AgentType.CLAUDE
        self._messages: list[Message] = []
        self._is_loading = False

        # UI 빌드
        self._build_ui()

    def _get_session_service(self):
        """세션 서비스 반환 (지연 초기화)"""
        if self._session_service is None:
            app = self.get_root().get_application()
            self._session_service = app.get_session_service()
        return self._session_service

    def _build_ui(self):
        """UI 빌드"""
        # 기본 설정
        self.set_vexpand(True)

        # 빈 상태 페이지 (초기 상태)
        self._empty_page = Adw.StatusPage()
        self._empty_page.set_icon_name("system-users-symbolic")
        self._empty_page.set_title("세션을 선택하세요")
        self._empty_page.set_description("좌측 사이드바에서 세션을 선택하면 대화 내용이 표시됩니다")
        self._empty_page.set_vexpand(True)

        # 컨텐츠 영역 (스택)
        self._stack = Gtk.Stack()
        self._stack.add_named(self._empty_page, "empty")
        self._stack.set_visible_child_name("empty")

        # 대화 뷰
        self._conversation_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._conversation_box.set_vexpand(True)

        # 세션 헤더
        self._session_header = self._create_session_header()
        self._conversation_box.append(self._session_header)

        # 메시지 영역 (스크롤 가능)
        self._messages_scrolled = Gtk.ScrolledWindow()
        self._messages_scrolled.set_vexpand(True)
        self._messages_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._messages_scrolled.add_css_class("messages-container")

        # 메시지 목록
        self._messages_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self._messages_box.set_margin_start(16)
        self._messages_box.set_margin_end(16)
        self._messages_box.set_margin_top(16)
        self._messages_box.set_margin_bottom(16)
        self._messages_scrolled.set_child(self._messages_box)

        self._conversation_box.append(self._messages_scrolled)

        # 로딩 오버레이
        self._loading_overlay = self._create_loading_overlay()
        self._conversation_box.append(self._loading_overlay)

        self._stack.add_named(self._conversation_box, "conversation")
        self.append(self._stack)

    def _create_session_header(self) -> Adw.Bin:
        """세션 헤더 생성"""
        header = Adw.Bin()
        header.add_css_class("session-header")

        header_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        header_box.set_margin_start(16)
        header_box.set_margin_end(16)
        header_box.set_margin_top(12)
        header_box.set_margin_bottom(12)

        # 제목 행
        title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        # 세션 제목
        self._title_label = Gtk.Label(label="")
        self._title_label.add_css_class("title-1")
        self._title_label.add_css_class("bold")
        self._title_label.set_halign(Gtk.Align.START)
        self._title_label.set_ellipsize(Pango.EllipsizeMode.END)
        self._title_label.set_hexpand(True)
        self._title_label.set_width_chars(40)
        title_row.append(self._title_label)

        # 세션 정보 (메시지 수, 시간)
        info_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)

        self._message_count_label = Gtk.Label(label="")
        self._message_count_label.add_css_class("caption")
        self._message_count_label.add_css_class("dim-label")
        info_box.append(self._message_count_label)

        self._time_label = Gtk.Label(label="")
        self._time_label.add_css_class("caption")
        self._time_label.add_css_class("dim-label")
        info_box.append(self._time_label)

        info_box.set_halign(Gtk.Align.END)
        title_row.append(info_box)

        header_box.append(title_row)

        # 프로젝트/경로 정보
        self._path_label = Gtk.Label(label="")
        self._path_label.add_css_class("caption")
        self._path_label.add_css_class("dim-label")
        self._path_label.set_halign(Gtk.Align.START)
        self._path_label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self._path_label.set_width_chars(60)
        header_box.append(self._path_label)

        # 구분선
        separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        header_box.append(separator)

        header.set_child(header_box)
        return header

    def _create_loading_overlay(self) -> Gtk.Overlay:
        """로딩 오버레이 생성"""
        overlay = Gtk.Overlay()
        overlay.set_visible(False)

        # 배경 (dimmed)
        dimmer = Gtk.Box()
        dimmer.add_css_class("dimmer")
        dimmer.set_vexpand(True)

        # 스피너
        spinner_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        spinner_box.set_halign(Gtk.Align.CENTER)
        spinner_box.set_valign(Gtk.Align.CENTER)

        spinner = Gtk.Spinner()
        spinner.set_size_request(48, 48)
        spinner_box.append(spinner)

        loading_label = Gtk.Label(label="메시지 불러오는 중...")
        loading_label.add_css_class("caption")
        loading_label.add_css_class("dim-label")
        spinner_box.append(loading_label)

        overlay.set_child(dimmer)
        overlay.add_overlay(spinner_box)

        self._loading_spinner = spinner
        return overlay

    def load_session(self, session: Session, agent_type: AgentType) -> None:
        """세션 로드"""
        self._current_session = session
        self._current_agent_type = agent_type

        # 헤더 업데이트
        self._update_header(session)

        # 대화 뷰 표시
        self._stack.set_visible_child_name("conversation")

        # 메시지 로드
        self._load_messages()

    def clear(self) -> None:
        """뷰 초기화"""
        self._current_session = None
        self._messages = []
        self._clear_messages()
        self._stack.set_visible_child_name("empty")

    def _update_header(self, session: Session):
        """헤더 업데이트"""
        # 제목
        title = session.title
        if len(title) > 60:
            title = title[:60] + "..."
        self._title_label.set_label(title)

        # 메시지 수
        self._message_count_label.set_label(f"💬 {session.message_count}개 메시지")

        # 시간
        time_str = self._format_time(session.last_activity)
        self._time_label.set_label(f"🕐 {time_str}")

        # 경로
        path = session.project
        if len(path) > 80:
            path = "..." + path[-77:]
        self._path_label.set_label(f"📁 {path}")

    def _load_messages(self) -> None:
        """메시지 비동기 로드 (ThreadPoolExecutor 사용)"""
        if not self._current_session:
            return

        self._set_loading(True)

        # 메인 스레드에서 세션 서비스 참조 획득 (DI 패턴)
        session_service = self._get_session_service()

        def run_async_load():
            """별도 스레드에서 asyncio 루프 실행"""
            import asyncio

            async def load_and_update():
                try:
                    await session_service.load_messages(
                        self._current_session,
                        self._current_agent_type,
                        callback=lambda m: GLib.idle_add(self._on_messages_loaded, m)
                    )
                except Exception as e:
                    logger.error(f"메시지 로드 중 오류 발생: {e}")
                    error_msg = f"메시지 로드 실패: {e}"
                    GLib.idle_add(lambda: self._set_loading(False))
                    GLib.idle_add(lambda msg=error_msg: self.emit("error-occurred", msg))

            # 새로운 이벤트 루프 생성 및 실행
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(load_and_update())
            finally:
                loop.close()

        # 애플리케이션의 공유 ThreadPoolExecutor 사용
        app = self.get_root().get_application()
        executor = app.get_executor()
        executor.submit(run_async_load)

    def _on_messages_loaded(self, messages: list[Message]):
        """메시지 로드 완료 콜백"""
        self._messages = messages
        self._clear_messages()
        self._add_messages(messages)
        self._set_loading(False)

    def _clear_messages(self):
        """메시지 영역 초기화"""
        while (child := self._messages_box.get_first_child()) is not None:
            self._messages_box.remove(child)

    def _add_messages(self, messages: list[Message]):
        """메시지 목록 추가"""
        for message in messages:
            message_row = MessageRow(message)
            self._messages_box.append(message_row)

    def _set_loading(self, loading: bool):
        """로딩 상태 설정"""
        self._is_loading = loading
        self._loading_overlay.set_visible(loading)

        if loading:
            self._loading_spinner.start()
        else:
            self._loading_spinner.stop()

    def _format_time(self, dt: datetime) -> str:
        """시간 포맷팅"""
        # timezone-aware datetime 처리
        if dt.tzinfo is not None:
            now = datetime.now(timezone.utc)
        else:
            now = datetime.now()
        delta = now - dt

        if delta.days > 0:
            return dt.strftime("%Y년 %m월 %d일")
        elif delta.seconds >= 3600:
            hours = delta.seconds // 3600
            return f"{hours}시간 전"
        elif delta.seconds >= 60:
            minutes = delta.seconds // 60
            return f"{minutes}분 전"
        else:
            return "방금 전"


class MessageRow(Adw.Bin):
    """
    개별 메시지 행 위젯

    사용자/어시스턴트 메시지를 스타일링하여 표시
    """

    def __init__(self, message: Message):
        """메시지 행 초기화"""
        super().__init__()
        self.message = message

        self._build_ui()

    def _build_ui(self):
        """UI 빌드"""
        # 컨테이너
        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        container.set_margin_start(8)
        container.set_margin_end(8)
        container.set_margin_top(4)
        container.set_margin_bottom(4)

        # 메시지 역할에 따른 스타일
        is_user = self.message.role == MessageRole.USER

        if is_user:
            container.add_css_class("message-user")
        else:
            container.add_css_class("message-assistant")

        # 헤더 (역할 + 시간)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        # 역할 아이콘 + 라벨
        role_icon = Gtk.Label()
        role_label = Gtk.Label()

        if is_user:
            role_icon.set_label("👤")
            role_label.set_label("사용자")
            role_label.add_css_class("message-role-user")
        else:
            role_icon.set_label("🤖")
            role_label.set_label("어시스턴트")
            role_label.add_css_class("message-role-assistant")

        role_label.add_css_class("caption")
        role_label.add_css_class("bold")

        header.append(role_icon)
        header.append(role_label)

        header.set_hexpand(True)

        # 시간
        if self.message.timestamp:
            time_label = Gtk.Label(label=self._format_time(self.message.timestamp))
            time_label.add_css_class("caption")
            time_label.add_css_class("dim-label")
            header.append(time_label)

        container.append(header)

        # 메시지 내용
        content_label = Gtk.Label(label=self._get_content())
        content_label.set_halign(Gtk.Align.START)
        content_label.set_xalign(0)
        content_label.set_wrap(True)
        content_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        content_label.set_selectable(True)
        content_label.add_css_class("message-content")

        if is_user:
            content_label.add_css_class("message-content-user")
        else:
            content_label.add_css_class("message-content-assistant")

        container.append(content_label)

        # 모델 정보 (어시스턴트 메시지인 경우)
        if not is_user and self.message.model_id:
            model_label = Gtk.Label(label=f"모델: {self.message.model_id}")
            model_label.add_css_class("caption")
            model_label.add_css_class("dim-label")
            model_label.set_halign(Gtk.Align.START)
            container.append(model_label)

        self.set_child(container)

    def _get_content(self) -> str:
        """표시할 메시지 내용 반환"""
        content = self.message.content

        # 너무 긴 내용은 자르기
        if len(content) > 5000:
            content = content[:5000] + "\n\n... (내용이 너무 길어서 잘림)"

        return content

    def _format_time(self, dt: datetime) -> str:
        """시간 포맷팅"""
        return dt.strftime("%H:%M")

    def do_snapshot(self, snapshot: Gtk.Snapshot) -> None:
        """스냅샷 생성 (위젯 내용 캐싱)"""
        # 부모 클래스(Adw.Bin)의 기본 스냅샷 구현 호출
        Adw.Bin.do_snapshot(self, snapshot)
