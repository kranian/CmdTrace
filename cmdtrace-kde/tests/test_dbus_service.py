# CmdTrace KDE - D-Bus Service Tests
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
TDD tests for D-Bus Service that exposes CLI Bridge via D-Bus.
Tests follow RED-GREEN-REFACTOR cycle.
"""

import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime, timezone


# Test fixtures
@pytest.fixture
def sample_sessions_list():
    """Sample session list for testing."""
    return [
        {
            "sessionId": "abc123-def456-ghi789",
            "title": "Test Session",
            "project": "/home/user/projects/my-project",
            "preview": "Implementing feature X with TDD approach",
            "messageCount": 42,
            "lastTimestamp": "2026-01-16T10:30:00Z",
            "firstTimestamp": "2026-01-16T09:00:00Z",
            "tags": ["backend", "api"],
            "projectFolder": "/home/user/projects/my-project",
            "fileName": "abc123-def456-ghi789.jsonl"
        },
        {
            "sessionId": "xyz789-uvw456-rst123",
            "title": "Another Session",
            "project": "/home/user/projects/other-project",
            "preview": "Debugging authentication issues",
            "messageCount": 15,
            "lastTimestamp": "2026-01-15T14:20:00Z",
            "tags": ["debug"],
            "projectFolder": "/home/user/projects/other-project",
            "fileName": "xyz789-uvw456-rst123.jsonl"
        }
    ]


@pytest.fixture
def sample_session_json():
    """Sample session detail for testing."""
    return {
        "sessionId": "abc123-def456-ghi789",
        "title": "Test Session",
        "project": "/home/user/projects/my-project",
        "preview": "Implementing feature X with TDD approach",
        "messageCount": 42,
        "lastTimestamp": "2026-01-16T10:30:00Z",
        "firstTimestamp": "2026-01-16T09:00:00Z",
        "tags": ["backend", "api"],
        "projectFolder": "/home/user/projects/my-project",
        "fileName": "abc123-def456-ghi789.jsonl"
    }


@pytest.fixture
def sample_insights_json():
    """Sample insights data for testing."""
    return {
        "sessionId": "abc123-def456-ghi789",
        "toolCalls": [
            {"id": "tool1", "name": "Read", "timestamp": "2026-01-16T10:00:00Z"}
        ],
        "totalTokenUsage": {
            "inputTokens": 5000,
            "outputTokens": 3000,
            "cacheCreationInputTokens": 100,
            "cacheReadInputTokens": 200
        },
        "totalDurationMs": 3600000,
        "generatedAt": "2026-01-16T10:30:00Z"
    }


class TestDBusServiceCreation:
    """Test D-Bus service creation and initialization."""

    def test_service_creation(self):
        """SessionService should be creatable."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService()
        assert service is not None

    def test_service_with_custom_cli_path(self):
        """SessionService should accept custom CLI path."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService(cli_path="/custom/path/cmdtrace")
        assert service.cli_path == "/custom/path/cmdtrace"

    def test_service_with_custom_timeout(self):
        """SessionService should accept custom timeout."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService(timeout=60)
        assert service.timeout == 60

    def test_service_default_values(self):
        """SessionService should have sensible defaults."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService()
        assert service.cli_path == "cmdtrace"
        assert service.timeout >= 30


class TestDBusServiceListSessions:
    """Test ListSessions D-Bus method."""

    @pytest.mark.asyncio
    async def test_list_sessions_returns_json_string(self, sample_sessions_list):
        """ListSessions should return JSON string."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.list_sessions_async = AsyncMock(return_value=[])
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.ListSessions(100)

            # Result should be valid JSON
            parsed = json.loads(result)
            assert isinstance(parsed, list)

    @pytest.mark.asyncio
    async def test_list_sessions_with_limit(self, sample_sessions_list):
        """ListSessions should respect limit parameter."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.list_sessions_async = AsyncMock(return_value=[])
            MockBridge.return_value = mock_bridge

            service = SessionService()
            await service.ListSessions(50)

            mock_bridge.list_sessions_async.assert_called_once_with(limit=50)

    @pytest.mark.asyncio
    async def test_list_sessions_error_handling(self):
        """ListSessions should handle errors gracefully."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.cli_bridge import CLIError

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.list_sessions_async = AsyncMock(
                side_effect=CLIError("CLI failed")
            )
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.ListSessions(100)

            # Should return error in JSON format
            parsed = json.loads(result)
            assert "error" in parsed


class TestDBusServiceGetSession:
    """Test GetSession D-Bus method."""

    @pytest.mark.asyncio
    async def test_get_session_returns_json(self, sample_session_json):
        """GetSession should return JSON string."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_session = Session.from_dict(sample_session_json)
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(return_value=mock_session)
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.GetSession("abc123", False)

            parsed = json.loads(result)
            assert parsed["sessionId"] == "abc123-def456-ghi789"

    @pytest.mark.asyncio
    async def test_get_session_with_messages(self, sample_session_json):
        """GetSession should pass include_messages flag."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_session = Session.from_dict(sample_session_json)
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(return_value=mock_session)
            MockBridge.return_value = mock_bridge

            service = SessionService()
            await service.GetSession("abc123", True)

            mock_bridge.get_session_async.assert_called_once_with(
                "abc123", insights=False, messages=True
            )

    @pytest.mark.asyncio
    async def test_get_session_not_found(self):
        """GetSession should handle not found error."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.cli_bridge import SessionNotFoundError

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(
                side_effect=SessionNotFoundError("Session not found")
            )
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.GetSession("nonexistent", False)

            parsed = json.loads(result)
            assert "error" in parsed
            assert "not found" in parsed["error"].lower()


class TestDBusServiceGetSessionWithInsights:
    """Test GetSessionWithInsights D-Bus method."""

    @pytest.mark.asyncio
    async def test_get_session_with_insights(self, sample_session_json, sample_insights_json):
        """GetSessionWithInsights should return session with insights."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        combined = {**sample_session_json, "insights": sample_insights_json}

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_session = Session.from_dict(sample_session_json)
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(return_value=mock_session)
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.GetSessionWithInsights("abc123")

            # Should have called with insights=True
            mock_bridge.get_session_async.assert_called_once_with(
                "abc123", insights=True, messages=False
            )


class TestDBusServiceSearch:
    """Test Search D-Bus method."""

    @pytest.mark.asyncio
    async def test_search_returns_json(self, sample_sessions_list):
        """Search should return JSON string."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.search_async = AsyncMock(return_value=[])
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.Search("test query", 50)

            parsed = json.loads(result)
            assert isinstance(parsed, list)

    @pytest.mark.asyncio
    async def test_search_with_query_and_limit(self):
        """Search should pass query and limit."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.search_async = AsyncMock(return_value=[])
            MockBridge.return_value = mock_bridge

            service = SessionService()
            await service.Search("content:TDD project:myapp", 25)

            mock_bridge.search_async.assert_called_once_with(
                "content:TDD project:myapp", limit=25
            )


class TestDBusServiceResumeSession:
    """Test ResumeSession D-Bus method."""

    @pytest.mark.asyncio
    async def test_resume_session_launches_terminal(self, sample_session_json):
        """ResumeSession should launch terminal with claude --resume."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_session = Session.from_dict(sample_session_json)
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(return_value=mock_session)
            MockBridge.return_value = mock_bridge

            with patch("src.dbus.service.subprocess.Popen") as mock_popen:
                mock_popen.return_value = MagicMock()

                with patch("src.dbus.service.subprocess.run") as mock_run:
                    # Mock terminal detection to find konsole
                    mock_run.return_value = MagicMock(returncode=0, stdout="/usr/bin/konsole")

                    service = SessionService()
                    result = await service.ResumeSession("abc123")

                    assert result is True

    @pytest.mark.asyncio
    async def test_resume_session_not_found(self):
        """ResumeSession should return False if session not found."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.cli_bridge import SessionNotFoundError

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(
                side_effect=SessionNotFoundError("Not found")
            )
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.ResumeSession("nonexistent")

            assert result is False


class TestDBusServiceCheckCLIStatus:
    """Test CheckCLIStatus D-Bus method."""

    @pytest.mark.asyncio
    async def test_check_cli_available(self):
        """CheckCLIStatus should return True when CLI is available."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout="cmdtrace 1.0.0",
                stderr=""
            )

            service = SessionService()
            available, version = await service.CheckCLIStatus()

            assert available is True
            assert "1.0.0" in version

    @pytest.mark.asyncio
    async def test_check_cli_not_available(self):
        """CheckCLIStatus should return False when CLI is not found."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError("cmdtrace not found")

            service = SessionService()
            available, version = await service.CheckCLIStatus()

            assert available is False
            assert "not found" in version.lower()


class TestDBusServiceProperties:
    """Test D-Bus service properties."""

    def test_cli_path_property_read(self):
        """CLIPath property should be readable."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService(cli_path="/custom/cmdtrace")
        assert service.CLIPath == "/custom/cmdtrace"

    def test_cli_path_property_write(self):
        """CLIPath property should be writable."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService()
        service.CLIPath = "/new/path/cmdtrace"
        assert service.cli_path == "/new/path/cmdtrace"

    def test_timeout_property_read(self):
        """Timeout property should be readable."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService(timeout=45)
        assert service.Timeout == 45

    def test_timeout_property_write(self):
        """Timeout property should be writable."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService()
        service.Timeout = 90
        assert service.timeout == 90


class TestDBusServiceSignals:
    """Test D-Bus service signal emission."""

    def test_service_has_signal_methods(self):
        """SessionService should have signal emission methods."""
        from cmdtrace_kde.dbus.service import SessionService

        service = SessionService()

        # Check signal methods exist
        assert hasattr(service, "emit_sessions_changed")
        assert hasattr(service, "emit_operation_error")
        assert hasattr(service, "emit_loading_state_changed")

    @pytest.mark.asyncio
    async def test_loading_state_during_list_sessions(self):
        """ListSessions should emit loading state signals."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.list_sessions_async = AsyncMock(return_value=[])
            MockBridge.return_value = mock_bridge

            service = SessionService()
            service.emit_loading_state_changed = MagicMock()

            await service.ListSessions(100)

            # Should have been called at least once
            assert service.emit_loading_state_changed.call_count >= 1
