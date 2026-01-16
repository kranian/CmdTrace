"""
CmdTrace GTK 4 애플리케이션

Claude Code 및 OpenCode 세션을 위한 GNOME 데스크톱 애플리케이션
"""

__version__ = "0.1.0"
__author__ = "CmdTrace Contributors"
__license__ = "MIT"

# GTK 모듈 선택적 임포트 (테스트 환경에서는 건너뜀)
import os

if os.getenv("CMDTRACE_SKIP_GTK"):
    # 테스트 환경에서는 GTK 임포트 건너뜀
    pass
else:
    from .main import CmdTraceApplication, main
    from .ui import MainWindow, SessionDetailView, SessionListSidebar

    __all__ = [
        "main",
        "CmdTraceApplication",
        "MainWindow",
        "SessionListSidebar",
        "SessionDetailView",
    ]
