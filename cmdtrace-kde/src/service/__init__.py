# CmdTrace KDE Service Package
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
Service layer for CmdTrace KDE application.

Contains:
- models.py: Data models for Session, Message, etc.
- cli_bridge.py: Wrapper for cmdtrace-cli subprocess calls
- dbus_service.py: D-Bus service implementation using dbus-next
"""

from .models import Session, Message, MessageRole, SessionInsights

# CLIBridge will be imported when implemented
try:
    from .cli_bridge import CLIBridge
    __all__ = [
        "Session",
        "Message",
        "MessageRole",
        "SessionInsights",
        "CLIBridge",
    ]
except ImportError:
    __all__ = [
        "Session",
        "Message",
        "MessageRole",
        "SessionInsights",
    ]
