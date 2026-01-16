# CmdTrace KDE - Data Models
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
Data models for CmdTrace KDE application.

Defines Session, Message, and SessionInsights dataclasses that match
the JSON output format of cmdtrace-cli (Swift CLI).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class MessageRole(str, Enum):
    """메시지 역할 (user/assistant)."""

    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class Message:
    """Claude Code 메시지 모델."""

    role: MessageRole
    content: str
    timestamp: Optional[datetime] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Message:
        """JSON dict에서 Message 객체 생성."""
        role = MessageRole(data.get("role", "user"))
        content = data.get("content", "")

        timestamp = None
        if ts_str := data.get("timestamp"):
            try:
                timestamp = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        return cls(role=role, content=content, timestamp=timestamp)

    def to_dict(self) -> dict[str, Any]:
        """Message를 JSON-serializable dict로 변환."""
        result: dict[str, Any] = {
            "role": self.role.value,
            "content": self.content,
        }

        if self.timestamp:
            result["timestamp"] = self.timestamp.isoformat()

        return result


@dataclass
class Session:
    """Claude Code 세션 모델."""

    id: str
    project_name: str
    message_count: int
    last_activity: datetime
    title: str = ""
    preview: str = ""
    first_timestamp: Optional[datetime] = None
    custom_name: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    project_folder: Optional[str] = None
    file_name: Optional[str] = None
    messages: Optional[list[Message]] = None

    @property
    def resume_id(self) -> str:
        """claude --resume 명령용 세션 ID."""
        if self.file_name:
            return self.file_name.replace(".jsonl", "")
        if "/" in self.id:
            return self.id.split("/")[-1]
        return self.id

    @property
    def display_title(self) -> str:
        """표시용 제목 (custom_name 우선, 없으면 preview 앞부분)."""
        if self.custom_name:
            return self.custom_name
        return self.preview[:50] if self.preview else ""

    @property
    def date_group(self) -> str:
        """날짜 그룹 (Today, Yesterday, 또는 날짜)."""
        from datetime import date

        today = date.today()
        activity_date = self.last_activity.date()

        if activity_date == today:
            return "Today"
        elif activity_date == today.replace(day=today.day - 1) if today.day > 1 else today:
            # 간단한 어제 체크 (월/년 경계 고려 안함)
            diff = (today - activity_date).days
            if diff == 1:
                return "Yesterday"

        return self.last_activity.strftime("%b %d")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Session:
        """JSON dict에서 Session 객체 생성.

        cmdtrace-cli의 JSON 출력 형식과 호환.
        """
        # Parse lastTimestamp
        last_activity = datetime.now(timezone.utc)
        if ts_str := data.get("lastTimestamp"):
            try:
                last_activity = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        # Parse firstTimestamp
        first_timestamp = None
        if ts_str := data.get("firstTimestamp"):
            try:
                first_timestamp = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        # Extract project name from project path
        project_path = data.get("project", "")
        project_name = project_path.split("/")[-1] if project_path else ""

        return cls(
            id=data.get("sessionId", ""),
            project_name=project_name,
            message_count=data.get("messageCount", 0),
            last_activity=last_activity,
            title=data.get("title", ""),
            preview=data.get("preview", ""),
            first_timestamp=first_timestamp,
            custom_name=data.get("customName"),
            tags=data.get("tags", []),
            project_folder=data.get("projectFolder"),
            file_name=data.get("fileName"),
        )

    @classmethod
    def from_dict_list(cls, data_list: list[dict[str, Any]]) -> list[Session]:
        """JSON dict 리스트에서 Session 객체 리스트 생성."""
        return [cls.from_dict(data) for data in data_list]

    def to_dict(self) -> dict[str, Any]:
        """Session을 JSON-serializable dict로 변환.

        cmdtrace-cli의 JSON 출력 형식과 호환되는 키 이름 사용.
        """
        result: dict[str, Any] = {
            "sessionId": self.id,
            "title": self.title,
            "project": self.project_name,
            "preview": self.preview,
            "messageCount": self.message_count,
            "lastTimestamp": self.last_activity.isoformat(),
            "tags": self.tags,
        }

        if self.first_timestamp:
            result["firstTimestamp"] = self.first_timestamp.isoformat()
        if self.custom_name:
            result["customName"] = self.custom_name
        if self.project_folder:
            result["projectFolder"] = self.project_folder
        if self.file_name:
            result["fileName"] = self.file_name

        return result


@dataclass
class TokenUsage:
    """토큰 사용량."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        """총 토큰 수."""
        return (
            self.input_tokens
            + self.output_tokens
            + self.cache_creation_input_tokens
            + self.cache_read_input_tokens
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TokenUsage:
        """JSON dict에서 TokenUsage 생성."""
        return cls(
            input_tokens=data.get("inputTokens", 0),
            output_tokens=data.get("outputTokens", 0),
            cache_creation_input_tokens=data.get("cacheCreationInputTokens", 0),
            cache_read_input_tokens=data.get("cacheReadInputTokens", 0),
        )


@dataclass
class ToolCall:
    """도구 호출 기록."""

    id: str
    name: str
    timestamp: Optional[datetime] = None
    input_data: Optional[dict[str, Any]] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ToolCall:
        """JSON dict에서 ToolCall 생성."""
        timestamp = None
        if ts_str := data.get("timestamp"):
            try:
                timestamp = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            timestamp=timestamp,
            input_data=data.get("input"),
        )


@dataclass
class SessionInsights:
    """세션 인사이트 (분석 결과)."""

    session_id: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    total_duration_ms: int = 0
    generated_at: Optional[datetime] = None

    @property
    def total_tool_calls(self) -> int:
        """총 도구 호출 수."""
        return len(self.tool_calls)

    @property
    def input_tokens(self) -> int:
        """입력 토큰 수."""
        return self.token_usage.input_tokens

    @property
    def output_tokens(self) -> int:
        """출력 토큰 수."""
        return self.token_usage.output_tokens

    @property
    def total_tokens(self) -> int:
        """총 토큰 수."""
        return self.token_usage.total_tokens

    @property
    def estimated_cost(self) -> float:
        """예상 비용 (USD) - Sonnet 4 기준."""
        # Claude Sonnet 4 pricing (approximate)
        input_cost = self.token_usage.input_tokens * 0.000003
        output_cost = self.token_usage.output_tokens * 0.000015
        cache_cost = self.token_usage.cache_creation_input_tokens * 0.00000375
        return input_cost + output_cost + cache_cost

    @property
    def formatted_duration(self) -> str:
        """포맷된 세션 지속 시간."""
        seconds = self.total_duration_ms // 1000

        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            mins = seconds // 60
            secs = seconds % 60
            return f"{mins}m {secs}s" if secs > 0 else f"{mins}m"
        else:
            hours = seconds // 3600
            mins = (seconds % 3600) // 60
            return f"{hours}h {mins}m" if mins > 0 else f"{hours}h"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SessionInsights:
        """JSON dict에서 SessionInsights 생성."""
        # Parse tool calls
        tool_calls = [
            ToolCall.from_dict(tc) for tc in data.get("toolCalls", [])
        ]

        # Parse token usage
        token_usage = TokenUsage.from_dict(data.get("totalTokenUsage", {}))

        # Parse generated_at
        generated_at = None
        if ts_str := data.get("generatedAt"):
            try:
                generated_at = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        return cls(
            session_id=data.get("sessionId", ""),
            tool_calls=tool_calls,
            token_usage=token_usage,
            total_duration_ms=data.get("totalDurationMs", 0),
            generated_at=generated_at,
        )
