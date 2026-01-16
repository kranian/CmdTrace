"""
CmdTrace GTK 4 세션 목록 사이드바

세션 목록, 검색, 필터링 기능을 제공하는 사이드바 컴포넌트
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, GObject, Pango

from ..service.models import AgentType, Session, SessionFilter


logger = logging.getLogger(__name__)


class SessionListSidebar(Gtk.Box):
    """
    세션 목록 사이드바

    검색창, 필터 버튼, 세션 목록을 포함합니다.
    """

    __gtype_name__ = "SessionListSidebar"
    __gsignals__ = {
        "session-selected": (GObject.SIGNAL_RUN_FIRST, None, (object,)),
        "refresh-requested": (GObject.SIGNAL_RUN_FIRST, None, ()),
        "agent-changed": (GObject.SIGNAL_RUN_FIRST, None, (object,)),
    }

    def __init__(self):
        """세션 목록 사이드바 초기화"""
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self._sessions: list[Session] = []
        self._filtered_sessions: list[Session] = []
        self._selected_session: Optional[Session] = None
        self._current_agent_type = AgentType.CLAUDE
        self._search_text = ""
        self._is_loading = False

        # UI 빌드
        self._build_ui()

        # 검색 연결
        self._search_entry.connect("search-changed", self._on_search_changed)
        self._search_entry.connect("activate", self._on_search_activated)
        self._search_entry.connect("stop-search", self._on_search_stopped)

        # 필터 버튼 연결
        self._filter_button.connect("clicked", self._on_filter_clicked)

    def _build_ui(self):
        """UI 빌드"""
        # 기본 설정
        self.set_size_request(280, -1)
        self.set_vexpand(True)

        # 헤더 영역 (검색 + 필터)
        header_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        header_box.set_margin_top(8)
        header_box.set_margin_start(8)
        header_box.set_margin_end(8)
        header_box.set_margin_bottom(8)

        # 에이전트 선택 버튼
        self._agent_button = Gtk.MenuButton()
        self._agent_button.set_label("Claude")
        self._agent_button.add_css_class("pill")
        self._agent_button.set_halign(Gtk.Align.START)

        # 에이전트 팝오버
        agent_popover = Gtk.PopoverMenu()
        self._agent_button.set_popover(agent_popover)

        # 에이전트 메뉴 모델
        menu_section = Gio.Menu()
        menu_item_claude = Gio.MenuItem.new("Claude", "win.agent-claude")
        menu_item_opencode = Gio.MenuItem.new("OpenCode", "win.agent-opencode")
        menu_section.append_item(menu_item_claude)
        menu_section.append_item(menu_item_opencode)

        main_menu = Gio.Menu()
        main_menu.append_section(None, menu_section)
        agent_popover.set_menu_model(main_menu)

        header_box.append(self._agent_button)

        # 검색창
        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("세션 검색...")
        self._search_entry.set_hexpand(True)
        header_box.append(self._search_entry)

        # 필터 버튼
        filter_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        self._filter_button = Gtk.Button()
        self._filter_button.set_icon_name("funnel-symbolic")
        self._filter_button.set_tooltip_text("필터")
        self._filter_button.add_css_class("flat")
        filter_box.append(self._filter_button)

        # 즐겨찾기 필터 토글
        self._favorite_toggle = Gtk.ToggleButton()
        self._favorite_toggle.set_icon_name("star-outline-thick-symbolic")
        self._favorite_toggle.set_tooltip_text("즐겨찾기만 표시")
        self._favorite_toggle.add_css_class("flat")
        filter_box.append(self._favorite_toggle)

        filter_box.set_halign(Gtk.Align.START)
        header_box.append(filter_box)

        self.append(header_box)

        # 구분선
        separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        self.append(separator)

        # 스크릴 윈도우와 세션 목록
        self._scrolled_window = Gtk.ScrolledWindow()
        self._scrolled_window.set_vexpand(True)
        self._scrolled_window.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        # 세션 목록 (ListBox)
        self._session_list = Gtk.ListBox()
        self._session_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._session_list.add_css_class("navigation-sidebar")
        self._session_list.connect("row-activated", self._on_row_activated)

        # 빈 상태 페이지
        self._empty_page = Adw.StatusPage()
        self._empty_page.set_icon_name("edit-find-symbolic")
        self._empty_page.set_title("세션 없음")
        self._empty_page.set_description("검색 조건에 맞는 세션이 없습니다")
        self._empty_page.set_vexpand(True)

        # 스택 (목록/빈상태 전환)
        self._stack = Gtk.Stack()
        self._stack.add_named(self._session_list, "list")
        self._stack.add_named(self._empty_page, "empty")
        self._stack.set_visible_child_name("list")

        self._scrolled_window.set_child(self._stack)

        # 로딩 표시 (오버레이)
        # 주의: scrolled_window를 overlay의 자식으로 설정하고, overlay만 Box에 추가
        self._loading_overlay = Gtk.Overlay()
        self._loading_overlay.set_child(self._scrolled_window)
        self._loading_overlay.set_vexpand(True)

        self._loading_spinner = Gtk.Spinner()
        self._loading_spinner.set_halign(Gtk.Align.CENTER)
        self._loading_spinner.set_valign(Gtk.Align.CENTER)
        self._loading_spinner.set_size_request(48, 48)
        self._loading_spinner.set_visible(False)

        self._loading_overlay.add_overlay(self._loading_spinner)
        self.append(self._loading_overlay)

        # 하단 정보 바
        self._status_bar = self._create_status_bar()
        self.append(self._status_bar)

    def _create_status_bar(self) -> Adw.Bin:
        """하단 상태 바 생성"""
        status_bar = Adw.Bin()
        status_bar.add_css_class("toolbar")

        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        status_box.set_margin_start(12)
        status_box.set_margin_end(12)
        status_box.set_margin_top(8)
        status_box.set_margin_bottom(8)

        # 세션 수
        self._count_label = Gtk.Label(label="0개 세션")
        self._count_label.add_css_class("caption")
        self._count_label.add_css_class("dim-label")
        status_box.append(self._count_label)

        status_box.set_hexpand(True)
        status_box.set_halign(Gtk.Align.START)

        # 새로고침 버튼
        refresh_button = Gtk.Button()
        refresh_button.set_icon_name("view-refresh-symbolic")
        refresh_button.set_tooltip_text("새로고침 (F5)")
        refresh_button.add_css_class("flat")
        refresh_button.connect("clicked", lambda _: self.emit("refresh-requested"))
        status_box.append(refresh_button)

        status_bar.set_child(status_box)
        return status_bar

    def set_sessions(self, sessions: list[Session]) -> None:
        """세션 목록 설정"""
        self._sessions = sessions
        self._apply_filter()
        self._update_session_list()
        self._update_status_bar()

    def set_loading(self, loading: bool) -> None:
        """로딩 상태 설정"""
        self._is_loading = loading

        if loading:
            self._loading_spinner.set_visible(True)
            self._loading_spinner.start()
        else:
            self._loading_spinner.set_visible(False)
            self._loading_spinner.stop()

    def focus_search(self) -> None:
        """검색창에 포커스"""
        self._search_entry.grab_focus()

    def handle_escape(self) -> bool:
        """ESC 키 처리"""
        if self._search_entry.get_text():
            # 검색창에 내용이 있으면 초기화
            self._search_entry.set_text("")
            return True
        return False

    def _apply_filter(self):
        """필터 적용"""
        filter_obj = SessionFilter(query=self._search_text)

        # SessionFilter.matches 메서드를 사용한 필터링
        self._filtered_sessions = [
            s for s in self._sessions
            if filter_obj.matches(s)
        ]

        # 즐겨찾기 필터
        if self._favorite_toggle.get_active():
            # TODO: 즐겨찾기 구현 필요
            pass

    def _update_session_list(self):
        """세션 목록 업데이트"""
        # 기존 항목 제거
        while (row := self._session_list.get_row_at_index(0)) is not None:
            self._session_list.remove(row)

        # 빈 상태 확인
        if not self._filtered_sessions:
            self._stack.set_visible_child_name("empty")
            return

        self._stack.set_visible_child_name("list")

        # 날짜별 그룹화
        grouped = self._group_sessions_by_date(self._filtered_sessions)

        # 그룹별로 행 추가
        for date_group, sessions in grouped:
            # 그룹 헤더
            header = Adw.Bin()
            header_label = Gtk.Label(label=date_group)
            header_label.add_css_class("caption")
            header_label.add_css_class("dim-label")
            header_label.add_css_class("heading")
            header_label.set_xalign(0)
            header_label.set_margin_start(12)
            header_label.set_margin_top(8)
            header_label.set_margin_bottom(4)
            header.set_child(header_label)
            self._session_list.append(header)

            # 세션 행들
            for session in sessions:
                row = SessionRow(session)
                self._session_list.append(row)

    def _group_sessions_by_date(self, sessions: list[Session]) -> list[tuple[str, list[Session]]]:
        """세션을 날짜별로 그룹화"""
        now = datetime.now()
        today = now.date()
        yesterday = (now - timedelta(days=1)).date()

        grouped: dict[str, list[Session]] = {}

        for session in sessions:
            session_date = session.last_activity.date()

            if session_date == today:
                date_key = "오늘"
            elif session_date == yesterday:
                date_key = "어제"
            else:
                # 최근 7일 이내
                days_ago = (now.date() - session_date).days
                if days_ago <= 7:
                    date_key = f"{days_ago}일 전"
                else:
                    date_key = session.last_activity.strftime("%Y년 %m월")

            if date_key not in grouped:
                grouped[date_key] = []
            grouped[date_key].append(session)

        # 정렬: 오늘 → 어제 → 최근 → 오래된 순
        order = {"오늘": 0, "어제": 1}
        sorted_groups = sorted(
            grouped.items(),
            key=lambda x: (
                order.get(x[0], 999),
                -x[1][0].last_activity.timestamp() if x[1] else 0
            )
        )

        return sorted_groups

    def _update_status_bar(self):
        """상태 바 업데이트"""
        total_count = len(self._sessions)
        filtered_count = len(self._filtered_sessions)

        if self._search_text:
            self._count_label.set_label(f"{filtered_count}/{total_count}개 세션")
        else:
            self._count_label.set_label(f"{total_count}개 세션")

    def _on_search_changed(self, search_entry: Gtk.SearchEntry):
        """검색 텍스트 변경 이벤트"""
        self._search_text = search_entry.get_text()
        self._apply_filter()
        self._update_session_list()
        self._update_status_bar()

    def _on_search_activated(self, search_entry: Gtk.SearchEntry):
        """검색 실행 이벤트"""
        # 첫 번째 결과 선택
        if self._filtered_sessions:
            self._select_session(self._filtered_sessions[0])

    def _on_search_stopped(self, search_entry: Gtk.SearchEntry):
        """검색 중지 이벤트"""
        self._search_text = ""
        self._apply_filter()
        self._update_session_list()
        self._update_status_bar()

    def _on_filter_clicked(self, button: Gtk.Button):
        """필터 버튼 클릭 이벤트"""
        # TODO: 필터 다이얼로그 구현
        pass

    def _on_row_activated(self, list_box: Gtk.ListBox, row: Gtk.ListBoxRow):
        """행 활성화 이벤트 (세션 선택)"""
        # ListBox.append()는 자식을 ListBoxRow로 감싸므로 get_child()로 실제 SessionRow를 가져옴
        child = row.get_child()
        if isinstance(child, SessionRow):
            self._select_session(child.session)

    def _select_session(self, session: Session):
        """세션 선택"""
        self._selected_session = session

        # 선택 표시 해제
        for row in self._session_list.get_selected_rows():
            self._session_list.unselect_row(row)

        # 해당 행 찾기 및 선택 (GTK 4에서는 인덱스로 반복)
        index = 0
        while (row := self._session_list.get_row_at_index(index)) is not None:
            child = row.get_child()
            if isinstance(child, SessionRow) and child.session.id == session.id:
                self._session_list.select_row(row)
                break
            index += 1

        self.emit("session-selected", session)


class SessionRow(Adw.Bin):
    """
    개별 세션 행 위젯

    세션 제목, 미리보기, 메시지 수 등을 표시
    """

    def __init__(self, session: Session):
        """세션 행 초기화"""
        super().__init__()
        self.session = session

        self._build_ui()

    def _build_ui(self):
        """UI 빌드"""
        # 메인 컨테이너
        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        container.set_margin_start(12)
        container.set_margin_end(12)
        container.set_margin_top(8)
        container.set_margin_bottom(8)

        # 첫 번째 행: 제목 + 메시지 수
        first_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        first_row.set_hexpand(True)

        # 제목
        title_label = Gtk.Label(label=self._get_title())
        title_label.add_css_class("body")
        title_label.add_css_class("bold")
        title_label.set_halign(Gtk.Align.START)
        title_label.set_ellipsize(Pango.EllipsizeMode.END)
        title_label.set_hexpand(True)
        title_label.set_width_chars(20)
        first_row.append(title_label)

        # 메시지 수 배지
        badge = Gtk.Label(label=str(self.session.message_count))
        badge.add_css_class("caption")
        badge.add_css_class("dim-label")
        first_row.append(badge)

        container.append(first_row)

        # 두 번째 행: 미리보기
        preview_label = Gtk.Label(label=self._get_preview())
        preview_label.add_css_class("caption")
        preview_label.add_css_class("dim-label")
        preview_label.set_halign(Gtk.Align.START)
        preview_label.set_ellipsize(Pango.EllipsizeMode.END)
        preview_label.set_lines(2)
        container.append(preview_label)

        # 세 번째 행: 프로젝트 + 시간
        third_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        # 프로젝트
        project_label = Gtk.Label(label=self._get_project())
        project_label.add_css_class("caption")
        project_label.add_css_class("dim-label")
        project_label.set_ellipsize(Pango.EllipsizeMode.END)
        third_row.append(project_label)

        third_row.set_hexpand(True)

        # 시간
        time_label = Gtk.Label(label=self._get_time())
        time_label.add_css_class("caption")
        time_label.add_css_class("dim-label")
        third_row.append(time_label)

        container.append(third_row)

        self.set_child(container)

    def _get_title(self) -> str:
        """표시할 제목 반환"""
        title = self.session.title
        if len(title) > 40:
            return title[:40] + "..."
        return title

    def _get_preview(self) -> str:
        """표시할 미리보기 반환"""
        preview = self.session.preview
        if len(preview) > 60:
            return preview[:60] + "..."
        return preview or "미리보기 없음"

    def _get_project(self) -> str:
        """표시할 프로젝트명 반환"""
        project = self.session.project
        if len(project) > 25:
            return project[:25] + "..."
        return project

    def _get_time(self) -> str:
        """표시할 시간 반환"""
        # timezone-aware datetime 사용 (last_activity가 UTC timezone을 포함하므로)
        last_activity = self.session.last_activity
        if last_activity.tzinfo is not None:
            now = datetime.now(timezone.utc)
        else:
            now = datetime.now()
        delta = now - last_activity

        if delta.days > 0:
            return f"{delta.days}일 전"
        elif delta.seconds >= 3600:
            hours = delta.seconds // 3600
            return f"{hours}시간 전"
        elif delta.seconds >= 60:
            minutes = delta.seconds // 60
            return f"{minutes}분 전"
        else:
            return "방금 전"

    def do_snapshot(self, snapshot: Gtk.Snapshot) -> None:
        """스냅샷 생성 (위젯 내용 캐싱)"""
        # 부모 클래스(Adw.Bin)의 기본 스냅샷 구현 호출
        Adw.Bin.do_snapshot(self, snapshot)
