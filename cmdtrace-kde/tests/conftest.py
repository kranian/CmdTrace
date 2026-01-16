# CmdTrace KDE Test Configuration
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
Pytest configuration and fixtures for CmdTrace KDE tests.
"""

import pytest
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator
from unittest.mock import AsyncMock, MagicMock, patch

# Add src to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


@pytest.fixture
def sample_session_json() -> dict:
    """Provide sample session JSON data matching cmdtrace-cli output format."""
    return {
        "sessionId": "abc123-def456-ghi789",
        "title": "Test Session",
        "project": "/home/user/projects/my-project",
        "preview": "Implementing feature X with TDD approach",
        "messageCount": 42,
        "lastTimestamp": "2026-01-16T10:30:00Z",
        "firstTimestamp": "2026-01-16T09:00:00Z",
        "customName": None,
        "tags": ["backend", "api"],
        "projectFolder": "/home/user/projects/my-project",
        "fileName": "abc123-def456-ghi789.jsonl"
    }


@pytest.fixture
def sample_sessions_list(sample_session_json: dict) -> list[dict]:
    """Provide a list of sample sessions."""
    session1 = sample_session_json.copy()
    session2 = {
        "sessionId": "xyz789-uvw456-rst123",
        "title": "Another Session",
        "project": "/home/user/projects/another-project",
        "preview": "Fixing bug in authentication module",
        "messageCount": 15,
        "lastTimestamp": "2026-01-15T14:00:00Z",
        "firstTimestamp": "2026-01-15T13:30:00Z",
        "customName": "Auth Bug Fix",
        "tags": ["bugfix", "auth"],
        "projectFolder": "/home/user/projects/another-project",
        "fileName": "xyz789-uvw456-rst123.jsonl"
    }
    return [session1, session2]


@pytest.fixture
def sample_message_json() -> dict:
    """Provide sample message JSON data."""
    return {
        "role": "user",
        "content": "Please implement the session listing feature",
        "timestamp": "2026-01-16T10:30:00Z"
    }


@pytest.fixture
def mock_subprocess_run():
    """Mock subprocess.run for CLI bridge tests."""
    with patch("subprocess.run") as mock_run:
        yield mock_run


@pytest.fixture
def mock_asyncio_subprocess():
    """Mock asyncio.create_subprocess_exec for async CLI bridge tests."""
    with patch("asyncio.create_subprocess_exec") as mock_exec:
        yield mock_exec


@pytest.fixture
def sample_cli_output(sample_sessions_list: list[dict]) -> str:
    """Provide sample CLI JSON output."""
    return json.dumps(sample_sessions_list)


@pytest.fixture
def sample_insights_json() -> dict:
    """Provide sample session insights JSON data."""
    return {
        "sessionId": "abc123-def456-ghi789",
        "toolCalls": [
            {
                "id": "tool-001",
                "name": "read",
                "timestamp": "2026-01-16T10:00:00Z",
                "input": {"path": "/home/user/file.py"}
            }
        ],
        "toolStatistics": [
            {
                "toolName": "read",
                "count": 10,
                "category": "fileSystem"
            }
        ],
        "hookEvents": [],
        "totalTokenUsage": {
            "inputTokens": 5000,
            "outputTokens": 3000,
            "cacheCreationInputTokens": 100,
            "cacheReadInputTokens": 200
        },
        "modelUsage": [
            {
                "model": "claude-sonnet-4-20250514",
                "messageCount": 20,
                "tokenUsage": {
                    "inputTokens": 5000,
                    "outputTokens": 3000,
                    "cacheCreationInputTokens": 100,
                    "cacheReadInputTokens": 200
                }
            }
        ],
        "totalDurationMs": 3600000,
        "generatedAt": "2026-01-16T11:00:00Z",
        "fileChanges": [],
        "errorEvents": []
    }
