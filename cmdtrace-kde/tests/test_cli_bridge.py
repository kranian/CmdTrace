# CmdTrace KDE - CLI Bridge Tests
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
TDD tests for CLI Bridge that wraps cmdtrace-cli subprocess calls.
Tests follow RED-GREEN-REFACTOR cycle.
"""

import pytest
import json
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path


class TestCLIBridgeSync:
    """Test synchronous CLI Bridge methods."""

    def test_cli_bridge_creation(self):
        """CLIBridge should be creatable with default CLI path."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        bridge = CLIBridge()
        assert bridge is not None
        assert bridge.cli_path == "cmdtrace"

    def test_cli_bridge_custom_path(self):
        """CLIBridge should accept custom CLI path."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        bridge = CLIBridge(cli_path="/usr/local/bin/cmdtrace")
        assert bridge.cli_path == "/usr/local/bin/cmdtrace"

    def test_list_sessions_returns_sessions(
        self, mock_subprocess_run, sample_sessions_list
    ):
        """list_sessions should return list of Session objects."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge
        from cmdtrace_kde.service.models import Session

        # Mock successful CLI output
        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(sample_sessions_list),
            stderr=""
        )

        bridge = CLIBridge()
        sessions = bridge.list_sessions()

        assert len(sessions) == 2
        assert all(isinstance(s, Session) for s in sessions)
        assert sessions[0].id == "abc123-def456-ghi789"

    def test_list_sessions_with_format_json(self, mock_subprocess_run):
        """list_sessions should call CLI with --format json."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout="[]",
            stderr=""
        )

        bridge = CLIBridge()
        bridge.list_sessions()

        # Verify CLI was called with correct arguments
        mock_subprocess_run.assert_called_once()
        args = mock_subprocess_run.call_args[0][0]
        assert "--format" in args
        assert "json" in args

    def test_list_sessions_handles_empty_result(self, mock_subprocess_run):
        """list_sessions should handle empty session list."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout="[]",
            stderr=""
        )

        bridge = CLIBridge()
        sessions = bridge.list_sessions()

        assert sessions == []

    def test_list_sessions_raises_on_cli_error(self, mock_subprocess_run):
        """list_sessions should raise CLIError on CLI failure."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge, CLIError

        mock_subprocess_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="Error: CLI failed"
        )

        bridge = CLIBridge()

        with pytest.raises(CLIError) as exc_info:
            bridge.list_sessions()

        assert "CLI failed" in str(exc_info.value)

    def test_get_session_returns_session_detail(
        self, mock_subprocess_run, sample_session_json
    ):
        """get_session should return Session with details."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge
        from cmdtrace_kde.service.models import Session

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(sample_session_json),
            stderr=""
        )

        bridge = CLIBridge()
        session = bridge.get_session("abc123")

        assert isinstance(session, Session)
        assert session.id == "abc123-def456-ghi789"

    def test_get_session_with_insights(
        self, mock_subprocess_run, sample_session_json, sample_insights_json
    ):
        """get_session with insights=True should include insights data."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        # Combine session and insights in response
        combined = {**sample_session_json, "insights": sample_insights_json}
        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(combined),
            stderr=""
        )

        bridge = CLIBridge()
        session = bridge.get_session("abc123", insights=True)

        # Verify --insights flag was passed
        args = mock_subprocess_run.call_args[0][0]
        assert "--insights" in args or "-i" in args

    def test_get_session_with_messages(
        self, mock_subprocess_run, sample_session_json
    ):
        """get_session with messages=True should include messages."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(sample_session_json),
            stderr=""
        )

        bridge = CLIBridge()
        bridge.get_session("abc123", messages=True)

        # Verify --messages flag was passed
        args = mock_subprocess_run.call_args[0][0]
        assert "--messages" in args or "-m" in args

    def test_get_session_not_found(self, mock_subprocess_run):
        """get_session should raise SessionNotFoundError when session doesn't exist."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge, SessionNotFoundError

        mock_subprocess_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="Error: Session not found"
        )

        bridge = CLIBridge()

        with pytest.raises(SessionNotFoundError):
            bridge.get_session("nonexistent")

    def test_search_returns_matching_sessions(
        self, mock_subprocess_run, sample_sessions_list
    ):
        """search should return list of matching sessions."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge
        from cmdtrace_kde.service.models import Session

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(sample_sessions_list[:1]),  # Return first session
            stderr=""
        )

        bridge = CLIBridge()
        results = bridge.search("content:TDD")

        assert len(results) == 1
        assert isinstance(results[0], Session)

    def test_search_with_operators(self, mock_subprocess_run):
        """search should pass query operators to CLI."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout="[]",
            stderr=""
        )

        bridge = CLIBridge()
        bridge.search("content:error project:myapp")

        # Verify query was passed correctly
        args = mock_subprocess_run.call_args[0][0]
        # The query should be in the arguments
        assert any("content:error" in str(arg) for arg in args)

    def test_search_empty_results(self, mock_subprocess_run):
        """search should handle no matches gracefully."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout="[]",
            stderr=""
        )

        bridge = CLIBridge()
        results = bridge.search("nonexistent query")

        assert results == []


class TestCLIBridgeAsync:
    """Test asynchronous CLI Bridge methods."""

    @pytest.mark.asyncio
    async def test_async_list_sessions(self, sample_sessions_list):
        """list_sessions_async should return sessions asynchronously."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge
        from cmdtrace_kde.service.models import Session

        with patch("asyncio.create_subprocess_exec") as mock_exec:
            # Create mock process
            mock_process = AsyncMock()
            mock_process.communicate.return_value = (
                json.dumps(sample_sessions_list).encode(),
                b""
            )
            mock_process.returncode = 0
            mock_exec.return_value = mock_process

            bridge = CLIBridge()
            sessions = await bridge.list_sessions_async()

            assert len(sessions) == 2
            assert all(isinstance(s, Session) for s in sessions)

    @pytest.mark.asyncio
    async def test_async_get_session(self, sample_session_json):
        """get_session_async should return session asynchronously."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge
        from cmdtrace_kde.service.models import Session

        with patch("asyncio.create_subprocess_exec") as mock_exec:
            mock_process = AsyncMock()
            mock_process.communicate.return_value = (
                json.dumps(sample_session_json).encode(),
                b""
            )
            mock_process.returncode = 0
            mock_exec.return_value = mock_process

            bridge = CLIBridge()
            session = await bridge.get_session_async("abc123")

            assert isinstance(session, Session)
            assert session.id == "abc123-def456-ghi789"

    @pytest.mark.asyncio
    async def test_async_search(self, sample_sessions_list):
        """search_async should search asynchronously."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge
        from cmdtrace_kde.service.models import Session

        with patch("asyncio.create_subprocess_exec") as mock_exec:
            mock_process = AsyncMock()
            mock_process.communicate.return_value = (
                json.dumps(sample_sessions_list[:1]).encode(),
                b""
            )
            mock_process.returncode = 0
            mock_exec.return_value = mock_process

            bridge = CLIBridge()
            results = await bridge.search_async("query")

            assert len(results) == 1


class TestCLIBridgeErrorHandling:
    """Test error handling in CLI Bridge."""

    def test_handles_json_parse_error(self, mock_subprocess_run):
        """CLIBridge should handle invalid JSON gracefully."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge, CLIError

        mock_subprocess_run.return_value = MagicMock(
            returncode=0,
            stdout="invalid json {{{",
            stderr=""
        )

        bridge = CLIBridge()

        with pytest.raises(CLIError) as exc_info:
            bridge.list_sessions()

        assert "JSON" in str(exc_info.value) or "parse" in str(exc_info.value).lower()

    def test_handles_timeout(self, mock_subprocess_run):
        """CLIBridge should handle subprocess timeout."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge, CLITimeoutError
        import subprocess

        mock_subprocess_run.side_effect = subprocess.TimeoutExpired(
            cmd="cmdtrace", timeout=30
        )

        bridge = CLIBridge(timeout=30)

        with pytest.raises(CLITimeoutError):
            bridge.list_sessions()

    def test_handles_cli_not_found(self, mock_subprocess_run):
        """CLIBridge should handle CLI not found error."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge, CLINotFoundError

        mock_subprocess_run.side_effect = FileNotFoundError(
            "cmdtrace not found"
        )

        bridge = CLIBridge()

        with pytest.raises(CLINotFoundError):
            bridge.list_sessions()


class TestCLIBridgeConfiguration:
    """Test CLI Bridge configuration options."""

    def test_timeout_configuration(self):
        """CLIBridge should respect timeout configuration."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        bridge = CLIBridge(timeout=60)
        assert bridge.timeout == 60

    def test_default_timeout(self):
        """CLIBridge should have reasonable default timeout."""
        from cmdtrace_kde.service.cli_bridge import CLIBridge

        bridge = CLIBridge()
        assert bridge.timeout >= 30  # At least 30 seconds
