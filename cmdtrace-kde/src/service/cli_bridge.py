# CmdTrace KDE - CLI Bridge
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
CLI Bridge for cmdtrace-cli subprocess calls.

Provides both synchronous and asynchronous interfaces for calling
the cmdtrace CLI tool and parsing its JSON output.

Security Note:
- Uses subprocess.run with argument list (not shell=True) to prevent injection
- All user inputs are passed as separate arguments, not interpolated into strings
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from dataclasses import dataclass
from typing import Optional

from .models import Session, SessionInsights


class CLIError(Exception):
    """Base exception for CLI errors."""

    pass


class CLINotFoundError(CLIError):
    """Raised when cmdtrace CLI is not found."""

    pass


class CLITimeoutError(CLIError):
    """Raised when CLI command times out."""

    pass


class SessionNotFoundError(CLIError):
    """Raised when requested session is not found."""

    pass


@dataclass
class CLIBridge:
    """Bridge for calling cmdtrace-cli subprocess.

    Provides both sync and async methods for:
    - list_sessions: List all sessions
    - get_session: Get session details
    - search: Search sessions by query

    Args:
        cli_path: Path to cmdtrace CLI executable (default: "cmdtrace")
        timeout: Command timeout in seconds (default: 30)

    Security:
        Uses subprocess with argument list (shell=False) to prevent command injection.
        All inputs are passed as separate arguments, never interpolated into strings.
    """

    cli_path: str = "cmdtrace"
    timeout: int = 30

    def _run_command(self, args: list[str]) -> str:
        """Run CLI command synchronously and return stdout.

        Uses subprocess.run with shell=False for security.

        Args:
            args: Command arguments (without the CLI path)

        Returns:
            stdout as string

        Raises:
            CLINotFoundError: If CLI executable not found
            CLITimeoutError: If command times out
            CLIError: If CLI returns non-zero exit code
        """
        # Build command as list (safe from injection)
        cmd = [self.cli_path] + args

        try:
            # shell=False (default) prevents command injection
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                shell=False,  # Explicit for security clarity
            )

            if result.returncode != 0:
                stderr = result.stderr.strip()
                if "not found" in stderr.lower():
                    raise SessionNotFoundError(stderr)
                raise CLIError(f"CLI error (exit {result.returncode}): {stderr}")

            return result.stdout

        except FileNotFoundError as e:
            raise CLINotFoundError(f"CLI not found: {self.cli_path}") from e
        except subprocess.TimeoutExpired as e:
            raise CLITimeoutError(
                f"CLI command timed out after {self.timeout}s"
            ) from e

    async def _run_command_async(self, args: list[str]) -> str:
        """Run CLI command asynchronously and return stdout.

        Uses asyncio.create_subprocess_exec (not shell) for security.

        Args:
            args: Command arguments (without the CLI path)

        Returns:
            stdout as string

        Raises:
            CLINotFoundError: If CLI executable not found
            CLITimeoutError: If command times out
            CLIError: If CLI returns non-zero exit code
        """
        # Build command as list (safe from injection)
        cmd = [self.cli_path] + args

        try:
            # create_subprocess_exec is safer than create_subprocess_shell
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=self.timeout,
                )
            except asyncio.TimeoutError as e:
                process.kill()
                await process.wait()
                raise CLITimeoutError(
                    f"CLI command timed out after {self.timeout}s"
                ) from e

            if process.returncode != 0:
                stderr_str = stderr.decode().strip()
                if "not found" in stderr_str.lower():
                    raise SessionNotFoundError(stderr_str)
                raise CLIError(
                    f"CLI error (exit {process.returncode}): {stderr_str}"
                )

            return stdout.decode()

        except FileNotFoundError as e:
            raise CLINotFoundError(f"CLI not found: {self.cli_path}") from e

    def _parse_json(self, output: str) -> dict | list:
        """Parse JSON output from CLI.

        Args:
            output: JSON string from CLI

        Returns:
            Parsed JSON as dict or list

        Raises:
            CLIError: If JSON parsing fails
        """
        try:
            return json.loads(output)
        except json.JSONDecodeError as e:
            raise CLIError(f"Failed to parse JSON output: {e}") from e

    # ========== Synchronous Methods ==========

    def list_sessions(self, limit: int = 100) -> list[Session]:
        """List all sessions.

        Args:
            limit: Maximum number of sessions to return

        Returns:
            List of Session objects

        Raises:
            CLIError: If CLI command fails
        """
        args = ["list", "--format", "json", "--limit", str(limit)]
        output = self._run_command(args)
        data = self._parse_json(output)

        if not isinstance(data, list):
            return []

        return Session.from_dict_list(data)

    def get_session(
        self,
        session_id: str,
        insights: bool = False,
        messages: bool = False,
    ) -> Session:
        """Get session details by ID.

        Args:
            session_id: Session ID (full or prefix)
            insights: Include session insights
            messages: Include message content

        Returns:
            Session object with details

        Raises:
            SessionNotFoundError: If session not found
            CLIError: If CLI command fails
        """
        args = ["show", session_id, "--format", "json"]

        if insights:
            args.append("--insights")
        if messages:
            args.append("--messages")

        output = self._run_command(args)
        data = self._parse_json(output)

        if not isinstance(data, dict):
            raise CLIError(f"Unexpected response format for session {session_id}")

        return Session.from_dict(data)

    def search(self, query: str, limit: int = 50) -> list[Session]:
        """Search sessions by query.

        Args:
            query: Search query (supports operators like content:, project:)
            limit: Maximum number of results

        Returns:
            List of matching Session objects

        Raises:
            CLIError: If CLI command fails
        """
        args = ["search", query, "--format", "json", "--limit", str(limit)]
        output = self._run_command(args)
        data = self._parse_json(output)

        if not isinstance(data, list):
            return []

        # Search results might be in different format, handle both
        sessions = []
        for item in data:
            if "session" in item:
                # Search result format with score
                sessions.append(Session.from_dict(item["session"]))
            elif "sessionId" in item:
                # Direct session format
                sessions.append(Session.from_dict(item))

        return sessions

    # ========== Asynchronous Methods ==========

    async def list_sessions_async(self, limit: int = 100) -> list[Session]:
        """List all sessions asynchronously.

        Args:
            limit: Maximum number of sessions to return

        Returns:
            List of Session objects
        """
        args = ["list", "--format", "json", "--limit", str(limit)]
        output = await self._run_command_async(args)
        data = self._parse_json(output)

        if not isinstance(data, list):
            return []

        return Session.from_dict_list(data)

    async def get_session_async(
        self,
        session_id: str,
        insights: bool = False,
        messages: bool = False,
    ) -> Session:
        """Get session details asynchronously.

        Args:
            session_id: Session ID (full or prefix)
            insights: Include session insights
            messages: Include message content

        Returns:
            Session object with details
        """
        args = ["show", session_id, "--format", "json"]

        if insights:
            args.append("--insights")
        if messages:
            args.append("--messages")

        output = await self._run_command_async(args)
        data = self._parse_json(output)

        if not isinstance(data, dict):
            raise CLIError(f"Unexpected response format for session {session_id}")

        return Session.from_dict(data)

    async def search_async(self, query: str, limit: int = 50) -> list[Session]:
        """Search sessions asynchronously.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching Session objects
        """
        args = ["search", query, "--format", "json", "--limit", str(limit)]
        output = await self._run_command_async(args)
        data = self._parse_json(output)

        if not isinstance(data, list):
            return []

        sessions = []
        for item in data:
            if "session" in item:
                sessions.append(Session.from_dict(item["session"]))
            elif "sessionId" in item:
                sessions.append(Session.from_dict(item))

        return sessions
