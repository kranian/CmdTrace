# CmdTrace KDE - D-Bus Service Implementation
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
D-Bus service implementation for CmdTrace KDE.

Exposes CLI Bridge functionality via D-Bus for QML/Kirigami UI consumption.
Uses dbus-next for async D-Bus communication.

Security Note:
- All CLI operations are delegated to CLIBridge which uses subprocess safely
- No shell=True is used anywhere in the call chain
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from dataclasses import dataclass, field
from typing import Callable, Optional

from ..service.cli_bridge import (
    CLIBridge,
    CLIError,
    CLINotFoundError,
    CLITimeoutError,
    SessionNotFoundError,
)
from ..service.models import Session


@dataclass
class SessionService:
    """D-Bus service for session management.

    Wraps CLIBridge and exposes its methods via D-Bus interface.
    All methods return JSON strings for easy consumption by QML.

    Args:
        cli_path: Path to cmdtrace CLI executable (default: "cmdtrace")
        timeout: Command timeout in seconds (default: 30)
    """

    cli_path: str = "cmdtrace"
    timeout: int = 30

    # Signal callbacks (set by D-Bus adapter)
    _on_sessions_changed: Optional[Callable[[], None]] = field(
        default=None, repr=False
    )
    _on_operation_error: Optional[Callable[[str, str], None]] = field(
        default=None, repr=False
    )
    _on_loading_state_changed: Optional[Callable[[bool, str], None]] = field(
        default=None, repr=False
    )

    def __post_init__(self):
        """Initialize CLI bridge after dataclass initialization."""
        self._bridge = CLIBridge(cli_path=self.cli_path, timeout=self.timeout)

    # ========== D-Bus Properties ==========

    @property
    def CLIPath(self) -> str:
        """D-Bus property: Path to CLI executable."""
        return self.cli_path

    @CLIPath.setter
    def CLIPath(self, value: str) -> None:
        """Set CLI path and recreate bridge."""
        self.cli_path = value
        self._bridge = CLIBridge(cli_path=self.cli_path, timeout=self.timeout)

    @property
    def Timeout(self) -> int:
        """D-Bus property: Command timeout in seconds."""
        return self.timeout

    @Timeout.setter
    def Timeout(self, value: int) -> None:
        """Set timeout and recreate bridge."""
        self.timeout = value
        self._bridge = CLIBridge(cli_path=self.cli_path, timeout=self.timeout)

    # ========== Signal Emission Methods ==========

    def emit_sessions_changed(self) -> None:
        """Emit SessionsChanged signal."""
        if self._on_sessions_changed:
            self._on_sessions_changed()

    def emit_operation_error(self, operation: str, error_message: str) -> None:
        """Emit OperationError signal."""
        if self._on_operation_error:
            self._on_operation_error(operation, error_message)

    def emit_loading_state_changed(self, is_loading: bool, operation: str) -> None:
        """Emit LoadingStateChanged signal."""
        if self._on_loading_state_changed:
            self._on_loading_state_changed(is_loading, operation)

    # ========== D-Bus Methods ==========

    async def ListSessions(self, limit: int) -> str:
        """List all sessions.

        D-Bus method that returns JSON array of sessions.

        Args:
            limit: Maximum number of sessions to return

        Returns:
            JSON string: Array of session objects or error object
        """
        self.emit_loading_state_changed(True, "Loading sessions...")

        try:
            sessions = await self._bridge.list_sessions_async(limit=limit)
            result = [session.to_dict() for session in sessions]
            return json.dumps(result)

        except CLIError as e:
            self.emit_operation_error("ListSessions", str(e))
            return json.dumps({"error": str(e)})

        finally:
            self.emit_loading_state_changed(False, "")

    async def GetSession(self, session_id: str, include_messages: bool) -> str:
        """Get session details by ID.

        D-Bus method that returns JSON object with session details.

        Args:
            session_id: Session ID or prefix
            include_messages: Whether to include message content

        Returns:
            JSON string: Session object or error object
        """
        self.emit_loading_state_changed(True, f"Loading session {session_id}...")

        try:
            session = await self._bridge.get_session_async(
                session_id, insights=False, messages=include_messages
            )
            return json.dumps(session.to_dict())

        except SessionNotFoundError as e:
            self.emit_operation_error("GetSession", str(e))
            return json.dumps({"error": f"Session not found: {session_id}"})

        except CLIError as e:
            self.emit_operation_error("GetSession", str(e))
            return json.dumps({"error": str(e)})

        finally:
            self.emit_loading_state_changed(False, "")

    async def GetSessionWithInsights(self, session_id: str) -> str:
        """Get session with insights data.

        D-Bus method that returns JSON object with session and insights.

        Args:
            session_id: Session ID or prefix

        Returns:
            JSON string: Session object with insights or error object
        """
        self.emit_loading_state_changed(
            True, f"Loading session {session_id} with insights..."
        )

        try:
            session = await self._bridge.get_session_async(
                session_id, insights=True, messages=False
            )
            return json.dumps(session.to_dict())

        except SessionNotFoundError as e:
            self.emit_operation_error("GetSessionWithInsights", str(e))
            return json.dumps({"error": f"Session not found: {session_id}"})

        except CLIError as e:
            self.emit_operation_error("GetSessionWithInsights", str(e))
            return json.dumps({"error": str(e)})

        finally:
            self.emit_loading_state_changed(False, "")

    async def Search(self, query: str, limit: int) -> str:
        """Search sessions by query.

        D-Bus method that returns JSON array of matching sessions.

        Args:
            query: Search query (supports content:, project: operators)
            limit: Maximum number of results

        Returns:
            JSON string: Array of matching sessions or error object
        """
        self.emit_loading_state_changed(True, f"Searching: {query}...")

        try:
            sessions = await self._bridge.search_async(query, limit=limit)
            result = [session.to_dict() for session in sessions]
            return json.dumps(result)

        except CLIError as e:
            self.emit_operation_error("Search", str(e))
            return json.dumps({"error": str(e)})

        finally:
            self.emit_loading_state_changed(False, "")

    async def ResumeSession(self, session_id: str) -> bool:
        """Resume a session in terminal.

        D-Bus method that launches terminal with 'claude --resume' command.

        Args:
            session_id: Session ID to resume

        Returns:
            True if terminal was launched, False otherwise
        """
        try:
            # Get session to verify it exists and get resume_id
            session = await self._bridge.get_session_async(
                session_id, insights=False, messages=False
            )

            # Launch terminal with claude --resume command
            # Try common KDE terminal emulators
            terminal_cmd = self._find_terminal_command()
            if terminal_cmd:
                resume_cmd = f"claude --resume {session.resume_id}"
                subprocess.Popen(
                    [terminal_cmd, "-e", resume_cmd],
                    start_new_session=True,
                )
                return True

            return False

        except (SessionNotFoundError, CLIError):
            return False

    async def CheckCLIStatus(self) -> tuple[bool, str]:
        """Check if CLI is available.

        D-Bus method that checks CLI availability and returns version.

        Returns:
            Tuple of (available: bool, version_or_error: str)
        """
        try:
            result = subprocess.run(
                [self.cli_path, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0:
                return True, result.stdout.strip()
            else:
                return False, result.stderr.strip() or "Unknown error"

        except FileNotFoundError:
            return False, f"CLI not found: {self.cli_path}"

        except subprocess.TimeoutExpired:
            return False, "CLI version check timed out"

    # ========== Helper Methods ==========

    def _find_terminal_command(self) -> Optional[str]:
        """Find available terminal emulator.

        Checks for common KDE/Linux terminal emulators.

        Returns:
            Path to terminal command or None if not found
        """
        terminals = [
            "konsole",  # KDE default
            "gnome-terminal",
            "xfce4-terminal",
            "xterm",
            "alacritty",
            "kitty",
        ]

        for term in terminals:
            try:
                result = subprocess.run(
                    ["which", term],
                    capture_output=True,
                    text=True,
                    timeout=2,
                )
                if result.returncode == 0:
                    return term
            except (subprocess.TimeoutExpired, FileNotFoundError):
                continue

        return None
