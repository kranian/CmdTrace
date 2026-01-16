# CmdTrace KDE - D-Bus Module
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
D-Bus interface definitions and service implementation for CmdTrace KDE.

The interface XML is defined in org.cmdtrace.kde.xml and provides:
- Session listing and search
- Session details with insights
- CLI status checking
- Signals for UI updates
"""

from pathlib import Path

# Interface XML file path
INTERFACE_XML_PATH = Path(__file__).parent / "org.cmdtrace.kde.xml"

# D-Bus service name and object path
SERVICE_NAME = "org.cmdtrace.kde"
OBJECT_PATH = "/org/cmdtrace/kde"
INTERFACE_NAME = "org.cmdtrace.kde.SessionService"


def get_interface_xml() -> str:
    """Load the D-Bus interface XML definition.

    Returns:
        str: The XML interface definition
    """
    return INTERFACE_XML_PATH.read_text()


# Import service implementation
try:
    from .service import SessionService

    __all__ = [
        "INTERFACE_XML_PATH",
        "SERVICE_NAME",
        "OBJECT_PATH",
        "INTERFACE_NAME",
        "get_interface_xml",
        "SessionService",
    ]
except ImportError:
    __all__ = [
        "INTERFACE_XML_PATH",
        "SERVICE_NAME",
        "OBJECT_PATH",
        "INTERFACE_NAME",
        "get_interface_xml",
    ]
