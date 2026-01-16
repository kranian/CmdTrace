"""
CmdTrace GTK 4 메인 윈도우

Adw.ApplicationWindow를 사용한 메인 애플리케이션 윈도우
"""
import logging
from typing import Optional

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from ..service.models import AgentType, Session
from ..service.session_service import get_session_service
from .session_list import SessionListSidebar
from .session_detail import SessionDetailView


logger = logging.getLogger(__name__)


class MainWindow(Adw.ApplicationWindow):
    """
    CmdTrace 메인 윈도우

    좌측에 세션 목록 사이드바, 우측에 세션 상세 뷰를 표시하는
    Paned 레이아웃을 사용합니다.
    """

    def __init__(self, application: Adw.Application):
        """메인 윈도우 초기화"""
        super().__init__(application=application)

        self._application = application
        self._session_service = get_session_service()
        self._current_agent_type = AgentType.CLAUDE
        self._sessions: list[Session] = []
        self._selected_session: Optional[Session] = None

        # 윈도우 기본 설정
        self.set_default_size(1200, 800)
        self.set_title("CmdTrace")

        # UI 빌드
        self._build_ui()

        # 액션 설정
        self._setup_actions()

        # 키보드 단축키 설정
        self._setup_shortcuts()

        # 초기 데이터 로드
        self._load_sessions()

    def _build_ui(self):
        """UI 빌드"""
        # Adw.ToolbarView를 사용하여 헤더바와 콘텐츠 구성
        # (AdwApplicationWindow는 set_titlebar()를 지원하지 않음)
        self._toolbar_view = Adw.ToolbarView()

        # 헤더바 설정 (먼저 생성)
        self._setup_headerbar()
        self._toolbar_view.add_top_bar(self._headerbar)

        # 메인 Paned (수평 분할)
        self._paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self._paned.set_position(320)
        self._paned.set_resize_start_child(True)
        self._paned.set_shrink_start_child(False)
        self._paned.set_resize_end_child(True)
        self._paned.set_shrink_end_child(False)

        # 세션 목록 사이드바
        self._sidebar = SessionListSidebar()
        self._sidebar.connect("session-selected", self._on_session_selected)
        self._sidebar.connect("refresh-requested", self._on_refresh_requested)
        self._sidebar.connect("agent-changed", self._on_agent_changed)

        # 세션 상세 뷰
        self._detail_view = SessionDetailView()
        self._detail_view.connect("back-requested", self._on_back_requested)
        self._detail_view.connect("error-occurred", self._on_error_occurred)

        # Paned에 위젯 추가
        self._paned.set_start_child(self._sidebar)
        self._paned.set_end_child(self._detail_view)

        # ToastOverlay로 Paned 감싸기 (에러 알림용)
        self._toast_overlay = Adw.ToastOverlay()
        self._toast_overlay.set_child(self._paned)

        # ToolbarView에 콘텐츠 설정
        self._toolbar_view.set_content(self._toast_overlay)

        # 윈도우 콘텐츠 설정
        self.set_content(self._toolbar_view)

    def _setup_headerbar(self):
        """헤더바 설정"""
        self._headerbar = Adw.HeaderBar()

        # 제목 (선택된 세션 또는 기본 제목)
        self._title_label = Gtk.Label(label="CmdTrace")
        self._title_label.add_css_class("title")
        self._headerbar.set_title_widget(self._title_label)

        # 왼쪽 버튼들
        self._back_button = Gtk.Button(label="←")
        self._back_button.set_tooltip_text("뒤로가기 (Alt+Left)")
        self._back_button.set_visible(False)
        self._back_button.connect("clicked", self._on_back_clicked)
        self._headerbar.pack_start(self._back_button)

        # 오른쪽 버튼들
        self._refresh_button = Gtk.Button()
        self._refresh_button.set_icon_name("view-refresh-symbolic")
        self._refresh_button.set_tooltip_text("새로고침 (F5)")
        self._refresh_button.connect("clicked", self._on_refresh_clicked)
        self._headerbar.pack_end(self._refresh_button)

        # 에이전트 선택 메뉴 버튼
        self._agent_menu = Gtk.MenuButton()
        self._agent_menu.set_label("Claude")
        self._agent_menu.set_tooltip_text("에이전트 선택")

        # 에이전트 팝오버 메뉴
        self._agent_popover = Gtk.PopoverMenu()
        self._agent_menu.set_popover(self._agent_popover)
        self._headerbar.pack_end(self._agent_menu)

        # 메뉴 버튼
        self._menu_button = Gtk.MenuButton()
        self._menu_button.set_icon_name("open-menu-symbolic")

        # 기본 메뉴 팝오버
        menu_popover = Gtk.PopoverMenu()
        self._menu_button.set_popover(menu_popover)
        self._headerbar.pack_end(self._menu_button)
        # 참고: AdwApplicationWindow는 set_titlebar()를 지원하지 않음
        # 대신 _build_ui()에서 Adw.ToolbarView.add_top_bar()를 사용

    def _setup_actions(self):
        """액션 설정"""
        # 새로고침 액션
        refresh_action = Gio.SimpleAction.new("refresh", None)
        refresh_action.connect("activate", self._on_refresh_action)
        self.add_action(refresh_action)

        # 뒤로가기 액션
        back_action = Gio.SimpleAction.new("back", None)
        back_action.connect("activate", self._on_back_action)
        back_action.set_enabled(False)
        self.add_action(back_action)
        self._back_action = back_action

        # 검색 액션
        search_action = Gio.SimpleAction.new("search", None)
        search_action.connect("activate", self._on_search_action)
        self.add_action(search_action)

        # 애플리케이션에 액션 추가 (단축키 사용)
        app = self.get_application()
        app.set_accels_for_action("win.refresh", ["F5", "<Control>R"])
        app.set_accels_for_action("win.back", ["<Alt>Left", "Back"])
        app.set_accels_for_action("win.search", ["<Control>F", "<Control>slash"])

    def _setup_shortcuts(self):
        """키보드 단축기 설정"""
        # 키 컨트롤러 설정
        key_controller = Gtk.EventControllerKey()
        key_controller.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_controller)

    def _on_key_pressed(
        self,
        controller: Gtk.EventControllerKey,
        keyval: int,
        keycode: int,
        state: Gdk.ModifierType
    ) -> bool:
        """키보드 키 눌림 이벤트 처리"""
        # ESC: 사이드바로 포커스 이동 또는 검색 초기화
        if keyval == Gdk.KEY_Escape:
            return self._sidebar.handle_escape()

        # Ctrl+K: 검색창 포커스
        if state & Gdk.ModifierType.CONTROL_MASK and keyval == Gdk.KEY_k:
            self._sidebar.focus_search()
            return True

        return False

    def _load_sessions(self) -> None:
        """세션 목록 비동기 로드 (ThreadPoolExecutor 사용)"""
        self._sidebar.set_loading(True)

        def run_async_load():
            """별도 스레드에서 asyncio 루프 실행"""
            import asyncio

            async def load_and_update():
                try:
                    sessions = await self._session_service.load_sessions(
                        self._current_agent_type,
                        callback=lambda s: GLib.idle_add(self._on_sessions_loaded, s)
                    )
                except Exception as e:
                    logger.error(f"세션 로드 중 오류 발생: {e}")
                    GLib.idle_add(lambda: self._sidebar.set_loading(False))
                    GLib.idle_add(lambda: self._show_toast(f"세션 로드 실패: {e}"))

            # 새로운 이벤트 루프 생성 및 실행
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(load_and_update())
            finally:
                loop.close()

        # 애플리케이션의 공유 ThreadPoolExecutor 사용
        executor = self._application.get_executor()
        executor.submit(run_async_load)

    def _on_sessions_loaded(self, sessions: list[Session]):
        """세션 로드 완료 콜백"""
        self._sessions = sessions
        self._sidebar.set_sessions(sessions)
        self._sidebar.set_loading(False)

    def _on_session_selected(self, sidebar: SessionListSidebar, session: Session):
        """세션 선택 이벤트 처리"""
        self._selected_session = session

        # 헤더바 업데이트
        self._title_label.set_label(session.title[:50] + "..." if len(session.title) > 50 else session.title)
        self._back_button.set_visible(True)
        self._back_action.set_enabled(True)

        # 상세 뷰에 세션 로드
        self._detail_view.load_session(session, self._current_agent_type)

    def _on_refresh_requested(self, sidebar: SessionListSidebar):
        """새로고침 요청 이벤트 처리"""
        self._load_sessions()

    def _on_agent_changed(self, sidebar: SessionListSidebar, agent_type: AgentType):
        """에이전트 변경 이벤트 처리"""
        self._current_agent_type = agent_type

        # 에이전트 메뉴 라벨 업데이트
        if agent_type == AgentType.CLAUDE:
            self._agent_menu.set_label("Claude")
        else:
            self._agent_menu.set_label("OpenCode")

        # 세션 목록 다시 로드
        self._load_sessions()

    def _on_back_requested(self, detail_view: SessionDetailView):
        """뒤로가기 요청 이벤트 처리"""
        self._show_sidebar_only()

    def _on_back_clicked(self, button: Gtk.Button):
        """뒤로가기 버튼 클릭 처리"""
        self._show_sidebar_only()

    def _on_refresh_clicked(self, button: Gtk.Button):
        """새로고침 버튼 클릭 처리"""
        self._load_sessions()

    def _on_refresh_action(self, action: Gio.SimpleAction, parameter: None):
        """새로고침 액션 처리"""
        self._load_sessions()

    def _on_back_action(self, action: Gio.SimpleAction, parameter: None):
        """뒤로가기 액션 처리"""
        self._show_sidebar_only()

    def _on_search_action(self, action: Gio.SimpleAction, parameter: None):
        """검색 액션 처리"""
        self._sidebar.focus_search()

    def _show_sidebar_only(self):
        """사이드바만 표시 상태로 전환"""
        self._selected_session = None
        self._detail_view.clear()
        self._title_label.set_label("CmdTrace")
        self._back_button.set_visible(False)
        self._back_action.set_enabled(False)

    def _on_error_occurred(self, widget, message: str) -> None:
        """에러 발생 시그널 처리

        Args:
            widget: 시그널을 발생시킨 위젯
            message: 에러 메시지
        """
        self._show_toast(message)

    def _show_toast(self, message: str, timeout: int = 5) -> None:
        """Toast 알림 표시

        Args:
            message: 표시할 메시지
            timeout: 자동 닫힘 시간 (초)
        """
        toast = Adw.Toast(title=message)
        toast.set_timeout(timeout)
        self._toast_overlay.add_toast(toast)
