# CmdTrace KDE - Session Model Tests
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
TDD tests for Session and Message data models.
Tests follow RED-GREEN-REFACTOR cycle.
"""

import pytest
from datetime import datetime, timezone
from typing import Optional


class TestMessageRole:
    """Test MessageRole enum."""

    def test_user_role_exists(self):
        """MessageRole should have USER value."""
        from cmdtrace_kde.service.models import MessageRole
        assert MessageRole.USER == "user"

    def test_assistant_role_exists(self):
        """MessageRole should have ASSISTANT value."""
        from cmdtrace_kde.service.models import MessageRole
        assert MessageRole.ASSISTANT == "assistant"

    def test_role_from_string(self):
        """MessageRole should be creatable from string."""
        from cmdtrace_kde.service.models import MessageRole
        assert MessageRole("user") == MessageRole.USER
        assert MessageRole("assistant") == MessageRole.ASSISTANT


class TestMessage:
    """Test Message dataclass."""

    def test_message_creation_basic(self):
        """Message should be creatable with required fields."""
        from cmdtrace_kde.service.models import Message, MessageRole

        msg = Message(
            role=MessageRole.USER,
            content="Hello, Claude!",
        )

        assert msg.role == MessageRole.USER
        assert msg.content == "Hello, Claude!"

    def test_message_with_timestamp(self):
        """Message should accept optional timestamp."""
        from cmdtrace_kde.service.models import Message, MessageRole

        ts = datetime(2026, 1, 16, 10, 30, 0, tzinfo=timezone.utc)
        msg = Message(
            role=MessageRole.ASSISTANT,
            content="Hello! How can I help?",
            timestamp=ts
        )

        assert msg.timestamp == ts

    def test_message_from_json(self, sample_message_json):
        """Message should be deserializable from JSON dict."""
        from cmdtrace_kde.service.models import Message, MessageRole

        msg = Message.from_dict(sample_message_json)

        assert msg.role == MessageRole.USER
        assert msg.content == "Please implement the session listing feature"
        assert msg.timestamp is not None

    def test_message_to_dict(self):
        """Message should be serializable to dict."""
        from cmdtrace_kde.service.models import Message, MessageRole

        ts = datetime(2026, 1, 16, 10, 30, 0, tzinfo=timezone.utc)
        msg = Message(
            role=MessageRole.USER,
            content="Test content",
            timestamp=ts
        )

        data = msg.to_dict()

        assert data["role"] == "user"
        assert data["content"] == "Test content"
        assert "timestamp" in data


class TestSession:
    """Test Session dataclass."""

    def test_session_creation_minimal(self):
        """Session should be creatable with minimal required fields."""
        from cmdtrace_kde.service.models import Session

        session = Session(
            id="abc123-def456",
            project_name="my-project",
            message_count=10,
            last_activity=datetime(2026, 1, 16, 10, 30, 0, tzinfo=timezone.utc)
        )

        assert session.id == "abc123-def456"
        assert session.project_name == "my-project"
        assert session.message_count == 10

    def test_session_creation_full(self, sample_session_json):
        """Session should be creatable with all fields."""
        from cmdtrace_kde.service.models import Session

        session = Session.from_dict(sample_session_json)

        assert session.id == "abc123-def456-ghi789"
        assert session.project_name == "my-project"
        assert session.title == "Test Session"
        assert session.preview == "Implementing feature X with TDD approach"
        assert session.message_count == 42
        assert session.tags == ["backend", "api"]
        assert session.custom_name is None
        assert session.project_folder == "/home/user/projects/my-project"
        assert session.file_name == "abc123-def456-ghi789.jsonl"

    def test_session_from_json_list(self, sample_sessions_list):
        """Session.from_dict_list should parse list of sessions."""
        from cmdtrace_kde.service.models import Session

        sessions = Session.from_dict_list(sample_sessions_list)

        assert len(sessions) == 2
        assert sessions[0].id == "abc123-def456-ghi789"
        assert sessions[1].id == "xyz789-uvw456-rst123"

    def test_session_to_dict(self):
        """Session should be serializable to dict."""
        from cmdtrace_kde.service.models import Session

        session = Session(
            id="test-id",
            project_name="test-project",
            message_count=5,
            last_activity=datetime(2026, 1, 16, 10, 0, 0, tzinfo=timezone.utc),
            title="Test Title",
            preview="Test preview",
            tags=["tag1", "tag2"]
        )

        data = session.to_dict()

        assert data["sessionId"] == "test-id"
        assert data["project"] == "test-project"
        assert data["messageCount"] == 5
        assert data["tags"] == ["tag1", "tag2"]

    def test_session_resume_id(self):
        """Session should provide resume_id for CLI command."""
        from cmdtrace_kde.service.models import Session

        session = Session(
            id="abc123-def456",
            project_name="test",
            message_count=1,
            last_activity=datetime.now(timezone.utc),
            file_name="abc123-def456.jsonl"
        )

        assert session.resume_id == "abc123-def456"

    def test_session_resume_id_from_filename(self):
        """Session resume_id should strip .jsonl extension."""
        from cmdtrace_kde.service.models import Session

        session = Session(
            id="path/to/session",
            project_name="test",
            message_count=1,
            last_activity=datetime.now(timezone.utc),
            file_name="my-session-id.jsonl"
        )

        assert session.resume_id == "my-session-id"

    def test_session_display_title_with_custom_name(self):
        """Session display_title should prefer custom_name."""
        from cmdtrace_kde.service.models import Session

        session = Session(
            id="test",
            project_name="test",
            message_count=1,
            last_activity=datetime.now(timezone.utc),
            preview="Long preview text here",
            custom_name="My Custom Name"
        )

        assert session.display_title == "My Custom Name"

    def test_session_display_title_without_custom_name(self):
        """Session display_title should fallback to preview prefix."""
        from cmdtrace_kde.service.models import Session

        long_preview = "A" * 100
        session = Session(
            id="test",
            project_name="test",
            message_count=1,
            last_activity=datetime.now(timezone.utc),
            preview=long_preview
        )

        assert len(session.display_title) <= 50

    def test_session_date_group_today(self):
        """Session date_group should return 'Today' for today's sessions."""
        from cmdtrace_kde.service.models import Session

        session = Session(
            id="test",
            project_name="test",
            message_count=1,
            last_activity=datetime.now(timezone.utc)
        )

        assert session.date_group == "Today"

    def test_session_with_messages(self):
        """Session should accept optional messages list."""
        from cmdtrace_kde.service.models import Session, Message, MessageRole

        messages = [
            Message(role=MessageRole.USER, content="Hi"),
            Message(role=MessageRole.ASSISTANT, content="Hello!")
        ]

        session = Session(
            id="test",
            project_name="test",
            message_count=2,
            last_activity=datetime.now(timezone.utc),
            messages=messages
        )

        assert session.messages is not None
        assert len(session.messages) == 2


class TestSessionInsights:
    """Test SessionInsights dataclass."""

    def test_insights_from_json(self, sample_insights_json):
        """SessionInsights should be deserializable from JSON."""
        from cmdtrace_kde.service.models import SessionInsights

        insights = SessionInsights.from_dict(sample_insights_json)

        assert insights.session_id == "abc123-def456-ghi789"
        assert insights.total_tool_calls == 1
        assert insights.total_tokens > 0

    def test_insights_estimated_cost(self, sample_insights_json):
        """SessionInsights should calculate estimated cost."""
        from cmdtrace_kde.service.models import SessionInsights

        insights = SessionInsights.from_dict(sample_insights_json)

        # Cost should be non-negative
        assert insights.estimated_cost >= 0.0

    def test_insights_formatted_duration(self, sample_insights_json):
        """SessionInsights should format duration."""
        from cmdtrace_kde.service.models import SessionInsights

        insights = SessionInsights.from_dict(sample_insights_json)

        # 3600000ms = 1 hour
        assert "h" in insights.formatted_duration or "m" in insights.formatted_duration

    def test_insights_token_usage(self, sample_insights_json):
        """SessionInsights should provide token usage breakdown."""
        from cmdtrace_kde.service.models import SessionInsights

        insights = SessionInsights.from_dict(sample_insights_json)

        assert insights.input_tokens == 5000
        assert insights.output_tokens == 3000
        assert insights.total_tokens == 8300  # 5000 + 3000 + 100 + 200
