#!/usr/bin/env python3
"""
CmdTrace GTK 4 애플리케이션 메인 진입점

Adw.Application을 사용한 GTK 4 애플리케이션
"""
import asyncio
import logging
import sys
from concurrent.futures import ThreadPoolExecutor

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, Gtk

from .service.session_service import SessionService
from .ui.main_window import MainWindow

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CmdTraceApplication(Adw.Application):
    """
    CmdRange GTK 4 애플리케이션

    Adw.Application을 상속받아 GNOME 애플리케이션으로서의
    기본 기능을 제공합니다.
    """

    def __init__(self):
        """애플리케이션 초기화"""
        super().__init__(
            application_id="com.cmdtrace.gtk",
            flags=Gio.ApplicationFlags.FLAGS_NONE,
            resource_base_path=None
        )

        # 공유 ThreadPoolExecutor (비동기 작업용)
        self._executor = ThreadPoolExecutor(max_workers=2)

        # 세션 서비스 (의존성 주입 패턴)
        self._session_service = SessionService()

        # 애플리케이션 설정
        self._setup_css()

    def _setup_css(self):
        """CSS 스타일 설정"""
        # CSS 프로바이더 생성
        css_provider = Gtk.CssProvider()

        # CSS 스타일 정의
        css_data = """
        /* 메시지 컨테이너 */
        .messages-container {
            background-color: @window_bg_color;
        }

        /* 사용자 메시지 */
        .message-user {
            padding: 12px;
            border-radius: 8px;
            background-color: alpha(@accent_bg_color, 0.1);
            border-left: 3px solid @accent_color;
        }

        .message-role-user {
            color: @accent_color;
        }

        .message-content-user {
            color: @window_fg_color;
        }

        /* 어시스턴트 메시지 */
        .message-assistant {
            padding: 12px;
            border-radius: 8px;
            background-color: alpha(@card_bg_color, 0.5);
        }

        .message-role-assistant {
            color: @success_color;
        }

        .message-content-assistant {
            color: @window_fg_color;
        }

        /* 세션 헤더 */
        .session-header {
            background-color: @headerbar_bg_color;
            border-bottom: 1px solid @borders_color;
        }

        /* 로딩 오버레이 */
        .dimmer {
            background-color: alpha(@window_bg_color, 0.7);
        }

        /* 세션 행 선택 상태 */
        row:selected {
            background-color: alpha(@accent_bg_color, 0.3);
        }
        """

        try:
            css_provider.load_from_data(css_data.encode('utf-8'))
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(),
                css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        except Exception as e:
            logger.warning(f"CSS 로드 실패: {e}")

    def do_activate(self):
        """애플리케이션 활성화 (윈도우 생성)"""
        logger.info("CmdTrace GTK 4 애플리케이션 시작")

        # 메인 윈도우 생성
        win = MainWindow(application=self)
        win.present()

        logger.info("메인 윈도우 표시됨")

    def do_shutdown(self) -> None:
        """애플리케이션 종료 시 리소스 정리"""
        self._executor.shutdown(wait=False)
        Adw.Application.do_shutdown(self)

    def get_executor(self) -> ThreadPoolExecutor:
        """공유 ThreadPoolExecutor 반환"""
        return self._executor

    def get_session_service(self) -> SessionService:
        """세션 서비스 반환 (의존성 주입)"""
        return self._session_service

    def do_startup(self):
        """애플리케이션 시작"""
        Adw.Application.do_startup(self)

        # 액션 설정
        self._setup_actions()

        # 기본 GTK 설정
        self._setup_settings()

    def _setup_actions(self):
        """애플리케이션 액션 설정"""
        # 종료 액션
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", self._on_quit)
        self.add_action(quit_action)

        # 에이전트 변경 액션
        claude_action = Gio.SimpleAction.new("agent-claude", None)
        claude_action.connect("activate", self._on_agent_claude)
        self.add_action(claude_action)

        opencode_action = Gio.SimpleAction.new("agent-opencode", None)
        opencode_action.connect("activate", self._on_agent_opencode)
        self.add_action(opencode_action)

    def _setup_settings(self):
        """GTK 설정 - AdwStyleManager 사용"""
        style_manager = Adw.StyleManager.get_default()
        # 시스템 기본 색상 테마 사용 (라이트/다크 모드 자동 감지)
        style_manager.set_color_scheme(Adw.ColorScheme.DEFAULT)

    def _on_quit(self, action: Gio.SimpleAction, parameter: None):
        """종료 액션 핸들러"""
        logger.info("애플리케이션 종료 요청")
        self.quit()

    def _on_agent_claude(self, action: Gio.SimpleAction, parameter: None):
        """Claude 에이전트 선택 핸들러"""
        logger.info("Claude 에이전트 선택")
        # 메인 윈도우에 에이전트 변경 알림
        win = self.get_active_window()
        if win and hasattr(win, '_on_agent_changed'):
            from ..service.models import AgentType
            win._on_agent_changed(win, AgentType.CLAUDE)

    def _on_agent_opencode(self, action: Gio.SimpleAction, parameter: None):
        """OpenCode 에이전트 선택 핸들러"""
        logger.info("OpenCode 에이전트 선택")
        # 메인 윈도우에 에이전트 변경 알림
        win = self.get_active_window()
        if win and hasattr(win, '_on_agent_changed'):
            from ..service.models import AgentType
            win._on_agent_changed(win, AgentType.OPENCODE)


def main():
    """메인 진입점"""
    # 비동기 지원을 위한 GLib 설정
    # Python 3.11+의 asyncio와 GTK 4 통합
    try:
        # asyncio 이벤트 루프 설정
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # GTK 애플리케이션 생성 및 실행
        app = CmdTraceApplication()
        exit_status = app.run(sys.argv)

        logger.info(f"애플리케이션 종료 (상태: {exit_status})")
        sys.exit(exit_status)

    except KeyboardInterrupt:
        logger.info("사용자 인터럽트로 애플리케이션 종료")
        sys.exit(0)
    except Exception as e:
        logger.error(f"애플리케이션 실행 중 치명적 오류: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
