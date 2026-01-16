# CmdTrace KDE - Main Entry Point
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
CmdTrace KDE application entry point.

Initializes the Qt/Kirigami application, loads QML resources,
and starts the D-Bus service for session management.
"""

from __future__ import annotations

import sys
import signal
from pathlib import Path
from typing import Optional, TYPE_CHECKING

# Type hints only - actual imports in main()
if TYPE_CHECKING:
    from PyQt5.QtCore import QUrl, QCoreApplication
    from PyQt5.QtGui import QGuiApplication
    from PyQt5.QtQml import QQmlApplicationEngine

from .application import CmdTraceApplication


def main(argv: Optional[list[str]] = None) -> int:
    """Main entry point for CmdTrace KDE application.

    Initializes the Qt application, creates the D-Bus service,
    loads the QML interface, and runs the event loop.

    Args:
        argv: Command line arguments (defaults to sys.argv)

    Returns:
        int: Application exit code
    """
    # Qt imports - handle PyQt5, PyQt6, and PySide6
    try:
        from PyQt5.QtCore import QUrl, QCoreApplication
        from PyQt5.QtGui import QGuiApplication
        from PyQt5.QtQml import QQmlApplicationEngine
    except ImportError:
        try:
            from PyQt6.QtCore import QUrl, QCoreApplication
            from PyQt6.QtGui import QGuiApplication
            from PyQt6.QtQml import QQmlApplicationEngine
        except ImportError:
            try:
                from PySide6.QtCore import QUrl, QCoreApplication
                from PySide6.QtGui import QGuiApplication
                from PySide6.QtQml import QQmlApplicationEngine
            except ImportError:
                print("Error: Neither PyQt5, PyQt6 nor PySide6 is installed.", file=sys.stderr)
                print("Please install with: pip install PyQt5", file=sys.stderr)
                return 1

    if argv is None:
        argv = sys.argv

    # Create Qt application
    app = QGuiApplication(argv)

    # Create CmdTrace application configuration
    cmdtrace = CmdTraceApplication()

    # Set application metadata
    QCoreApplication.setOrganizationName(cmdtrace.organization)
    QCoreApplication.setOrganizationDomain("cmdtrace.org")
    QCoreApplication.setApplicationName(cmdtrace.name)
    QCoreApplication.setApplicationVersion(cmdtrace.version)

    # Create QML engine
    engine = QQmlApplicationEngine()

    # Add QML import paths
    for import_path in cmdtrace.get_qml_import_paths():
        engine.addImportPath(import_path)

    # Load main QML file
    qml_file = cmdtrace.main_qml_path
    if not qml_file.exists():
        print(f"Error: QML file not found: {qml_file}", file=sys.stderr)
        return 1

    engine.load(QUrl.fromLocalFile(str(qml_file)))

    # Check if QML loaded successfully
    if not engine.rootObjects():
        print("Error: Failed to load QML", file=sys.stderr)
        return 1

    # Handle SIGINT for clean shutdown
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    # Run event loop
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
