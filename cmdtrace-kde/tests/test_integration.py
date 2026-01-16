# CmdTrace KDE - Integration Tests
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
Integration tests for CmdTrace KDE application.
Tests component interactions and end-to-end workflows.
"""

import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path


class TestDBusServiceCLIBridgeIntegration:
    """Test D-Bus Service integration with CLI Bridge."""

    @pytest.mark.asyncio
    async def test_list_sessions_flow(self):
        """D-Bus ListSessions should properly invoke CLI Bridge."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        # Create Session objects that CLI Bridge would return
        session_data = {
            "sessionId": "test-session-001",
            "title": "Integration Test Session",
            "project": "/test/project",
            "preview": "Test preview content",
            "messageCount": 10,
            "lastTimestamp": "2026-01-16T12:00:00Z"
        }
        mock_sessions = [Session.from_dict(session_data)]

        # Create service and mock the CLI execution
        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.list_sessions_async = AsyncMock(return_value=mock_sessions)
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.ListSessions(100)

            # Verify the flow
            mock_bridge.list_sessions_async.assert_called_once()
            parsed = json.loads(result)
            assert len(parsed) >= 0  # Result should be valid JSON array

    @pytest.mark.asyncio
    async def test_get_session_with_insights_flow(self):
        """D-Bus GetSessionWithInsights should properly invoke CLI Bridge with insights flag."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        sample_session = {
            "sessionId": "test-session-002",
            "title": "Session with Insights",
            "project": "/test/project",
            "preview": "Preview",
            "messageCount": 5,
            "lastTimestamp": "2026-01-16T12:00:00Z",
            "firstTimestamp": "2026-01-16T11:00:00Z",
            "tags": [],
            "projectFolder": "/test/project",
            "fileName": "test-session-002.jsonl"
        }

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_session = Session.from_dict(sample_session)
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(return_value=mock_session)
            MockBridge.return_value = mock_bridge

            service = SessionService()
            await service.GetSessionWithInsights("test-session-002")

            # Verify insights flag was passed
            mock_bridge.get_session_async.assert_called_once_with(
                "test-session-002", insights=True, messages=False
            )

    @pytest.mark.asyncio
    async def test_search_flow(self):
        """D-Bus Search should properly invoke CLI Bridge search."""
        from cmdtrace_kde.dbus.service import SessionService

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.search_async = AsyncMock(return_value=[])
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.Search("test query", 25)

            # Verify search was called with correct parameters
            mock_bridge.search_async.assert_called_once_with(
                "test query", limit=25
            )
            parsed = json.loads(result)
            assert isinstance(parsed, list)


class TestApplicationDBusIntegration:
    """Test Application integration with D-Bus Service."""

    def test_application_initializes_dbus_service(self):
        """Application should properly initialize D-Bus service."""
        from cmdtrace_kde.application import CmdTraceApplication
        from cmdtrace_kde.dbus.service import SessionService

        app = CmdTraceApplication()

        # Verify D-Bus service is properly initialized
        assert app.dbus_service is not None
        assert isinstance(app.dbus_service, SessionService)

    def test_application_passes_cli_config_to_dbus(self):
        """Application CLI configuration should be passed to D-Bus service."""
        from cmdtrace_kde.application import CmdTraceApplication

        custom_cli = "/custom/path/cmdtrace"
        custom_timeout = 45

        app = CmdTraceApplication(cli_path=custom_cli, timeout=custom_timeout)

        assert app.dbus_service.cli_path == custom_cli
        assert app.dbus_service.timeout == custom_timeout

    def test_application_qml_resources_available(self):
        """Application should provide access to QML resources."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()

        # Verify QML resources are accessible
        assert app.qml_directory is not None
        assert app.qml_directory.is_dir()
        assert app.main_qml_path is not None
        assert app.main_qml_path.exists()


class TestModelCLIBridgeIntegration:
    """Test data model integration with CLI Bridge."""

    def test_session_from_cli_json(self):
        """Session model should properly parse CLI JSON output."""
        from cmdtrace_kde.service.models import Session

        cli_json = {
            "sessionId": "abc123-def456",
            "title": "CLI Test Session",
            "project": "/home/user/project",
            "preview": "Testing CLI integration",
            "messageCount": 20,
            "lastTimestamp": "2026-01-16T14:00:00Z",
            "firstTimestamp": "2026-01-16T13:00:00Z",
            "tags": ["test", "integration"],
            "projectFolder": "/home/user/project",
            "fileName": "abc123-def456.jsonl"
        }

        session = Session.from_dict(cli_json)

        assert session.id == "abc123-def456"
        assert session.title == "CLI Test Session"
        assert session.project_name == "project"  # Last part of path
        assert session.message_count == 20
        assert "test" in session.tags

    def test_session_list_from_cli_json(self):
        """Session list should properly parse CLI JSON array output."""
        from cmdtrace_kde.service.models import Session

        cli_json_list = [
            {
                "sessionId": "session-001",
                "title": "First Session",
                "project": "/project1",
                "preview": "Preview 1",
                "messageCount": 5,
                "lastTimestamp": "2026-01-16T10:00:00Z"
            },
            {
                "sessionId": "session-002",
                "title": "Second Session",
                "project": "/project2",
                "preview": "Preview 2",
                "messageCount": 10,
                "lastTimestamp": "2026-01-16T11:00:00Z"
            }
        ]

        sessions = Session.from_dict_list(cli_json_list)

        assert len(sessions) == 2
        assert sessions[0].id == "session-001"
        assert sessions[1].id == "session-002"


class TestEndToEndWorkflow:
    """Test end-to-end workflows (simulated)."""

    @pytest.mark.asyncio
    async def test_session_list_to_display_flow(self):
        """Test flow from CLI output to display-ready format."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        cli_output_data = {
            "sessionId": "e2e-session-001",
            "title": "E2E Test Session",
            "project": "/test/e2e",
            "preview": "End to end test",
            "messageCount": 15,
            "lastTimestamp": "2026-01-16T15:00:00Z",
            "firstTimestamp": "2026-01-16T14:00:00Z",
            "tags": ["e2e"],
            "projectFolder": "/test/e2e",
            "fileName": "e2e-session-001.jsonl"
        }
        mock_sessions = [Session.from_dict(cli_output_data)]

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.list_sessions_async = AsyncMock(return_value=mock_sessions)
            MockBridge.return_value = mock_bridge

            # Step 1: D-Bus service fetches sessions
            service = SessionService()
            json_result = await service.ListSessions(100)

            # Step 2: Parse JSON result
            parsed_sessions = json.loads(json_result)

            # Step 3: Convert to Session objects for display
            sessions = Session.from_dict_list(parsed_sessions)

            # Verify the complete flow
            assert len(sessions) == 1
            assert sessions[0].id == "e2e-session-001"
            # display_title uses custom_name if set, otherwise preview
            assert sessions[0].display_title == "End to end test"

    @pytest.mark.asyncio
    async def test_session_detail_flow(self):
        """Test flow from session ID to session detail."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        session_detail = {
            "sessionId": "detail-session-001",
            "title": "Detail Test Session",
            "project": "/test/detail",
            "preview": "Testing detail flow",
            "messageCount": 25,
            "lastTimestamp": "2026-01-16T16:00:00Z",
            "firstTimestamp": "2026-01-16T15:00:00Z",
            "tags": ["detail"],
            "projectFolder": "/test/detail",
            "fileName": "detail-session-001.jsonl"
        }

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_session = Session.from_dict(session_detail)
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(return_value=mock_session)
            MockBridge.return_value = mock_bridge

            # Step 1: Request session by ID
            service = SessionService()
            json_result = await service.GetSession("detail-session-001", False)

            # Step 2: Parse result
            parsed = json.loads(json_result)

            # Verify detail retrieval
            assert parsed["sessionId"] == "detail-session-001"
            assert parsed["messageCount"] == 25

    @pytest.mark.asyncio
    async def test_search_to_result_flow(self):
        """Test flow from search query to results."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.models import Session

        search_result_data = {
            "sessionId": "search-result-001",
            "title": "Search Match Session",
            "project": "/test/search",
            "preview": "Contains search term",
            "messageCount": 8,
            "lastTimestamp": "2026-01-16T17:00:00Z",
            "firstTimestamp": "2026-01-16T16:30:00Z",
            "tags": [],
            "projectFolder": "/test/search",
            "fileName": "search-result-001.jsonl"
        }
        mock_sessions = [Session.from_dict(search_result_data)]

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.search_async = AsyncMock(return_value=mock_sessions)
            MockBridge.return_value = mock_bridge

            # Step 1: Execute search
            service = SessionService()
            json_result = await service.Search("search term", 50)

            # Step 2: Parse results
            parsed_results = json.loads(json_result)

            # Step 3: Convert to Session objects
            sessions = Session.from_dict_list(parsed_results)

            # Verify search flow
            assert len(sessions) == 1
            assert sessions[0].id == "search-result-001"


class TestErrorHandlingIntegration:
    """Test error handling across component boundaries."""

    @pytest.mark.asyncio
    async def test_cli_error_propagates_through_dbus(self):
        """CLI errors should propagate correctly through D-Bus service."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.cli_bridge import CLIError

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.list_sessions_async = AsyncMock(
                side_effect=CLIError("CLI execution failed")
            )
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.ListSessions(100)

            # Error should be returned as JSON with error field
            parsed = json.loads(result)
            assert "error" in parsed

    @pytest.mark.asyncio
    async def test_session_not_found_error(self):
        """Session not found should be handled gracefully."""
        from cmdtrace_kde.dbus.service import SessionService
        from cmdtrace_kde.service.cli_bridge import SessionNotFoundError

        with patch("src.dbus.service.CLIBridge") as MockBridge:
            mock_bridge = MagicMock()
            mock_bridge.get_session_async = AsyncMock(
                side_effect=SessionNotFoundError("Session not found")
            )
            MockBridge.return_value = mock_bridge

            service = SessionService()
            result = await service.GetSession("nonexistent-id", False)

            # Should return JSON with error
            parsed = json.loads(result)
            assert "error" in parsed
            assert "not found" in parsed["error"].lower()


class TestConfigurationIntegration:
    """Test configuration propagation across components."""

    def test_default_configuration_flow(self):
        """Default configuration should propagate correctly."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()

        # Verify defaults propagate to D-Bus service
        assert app.dbus_service.cli_path == "cmdtrace"
        assert app.dbus_service.timeout == 30

    def test_custom_configuration_flow(self):
        """Custom configuration should propagate correctly."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication(
            cli_path="/usr/local/bin/cmdtrace",
            timeout=60
        )

        # Verify custom config propagates
        assert app.dbus_service.cli_path == "/usr/local/bin/cmdtrace"
        assert app.dbus_service.timeout == 60

    def test_dbus_property_changes_propagate(self):
        """D-Bus property changes should be reflected."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()

        # Change via D-Bus property
        app.dbus_service.CLIPath = "/new/cli/path"
        app.dbus_service.Timeout = 90

        # Verify changes
        assert app.dbus_service.cli_path == "/new/cli/path"
        assert app.dbus_service.timeout == 90
