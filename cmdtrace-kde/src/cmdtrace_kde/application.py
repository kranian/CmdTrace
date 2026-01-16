# CmdTrace KDE - Application Class
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
CmdTrace KDE application class.

Provides application configuration and resource management
for the Kirigami/QML frontend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# Import path resolution
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.dbus.service import SessionService


@dataclass
class CmdTraceApplication:
    """CmdTrace KDE application configuration and resources.

    Manages application metadata, QML resource paths, and D-Bus service
    integration for the Kirigami frontend.

    Args:
        cli_path: Path to cmdtrace CLI executable (default: "cmdtrace")
        timeout: CLI command timeout in seconds (default: 30)
    """

    # Configuration
    cli_path: str = "cmdtrace"
    timeout: int = 30

    # Application metadata
    name: str = field(default="CmdTrace", init=False)
    version: str = field(default="0.1.0", init=False)
    organization: str = field(default="org.cmdtrace", init=False)
    desktop_file_name: str = field(default="org.cmdtrace.kde", init=False)
    icon_name: str = field(default="utilities-terminal", init=False)

    # Internal state
    _dbus_service: Optional[SessionService] = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        """Initialize D-Bus service after dataclass initialization."""
        self._dbus_service = SessionService(
            cli_path=self.cli_path,
            timeout=self.timeout,
        )

    @property
    def dbus_service(self) -> SessionService:
        """Get the D-Bus session service.

        Returns:
            SessionService: The D-Bus service for session management
        """
        if self._dbus_service is None:
            self._dbus_service = SessionService(
                cli_path=self.cli_path,
                timeout=self.timeout,
            )
        return self._dbus_service

    @property
    def qml_directory(self) -> Path:
        """Get the QML resources directory path.

        Returns:
            Path: Absolute path to the QML directory
        """
        return Path(__file__).parent / "qml"

    @property
    def main_qml_path(self) -> Path:
        """Get the Main.qml file path.

        Returns:
            Path: Absolute path to Main.qml
        """
        return self.qml_directory / "Main.qml"

    def get_qml_import_paths(self) -> list[str]:
        """Get QML import paths for the engine.

        Returns:
            List of directory paths to add to QML import path
        """
        return [str(self.qml_directory)]
