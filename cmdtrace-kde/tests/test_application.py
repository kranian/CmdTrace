# CmdTrace KDE - Application Tests
# Copyright (c) 2026 kranian
# SPDX-License-Identifier: MIT

"""
TDD tests for CmdTrace KDE application launcher.
Tests follow RED-GREEN-REFACTOR cycle.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock


class TestApplicationCreation:
    """Test application class creation and initialization."""

    def test_application_class_exists(self):
        """Application class should be importable."""
        from cmdtrace_kde.application import CmdTraceApplication

        assert CmdTraceApplication is not None

    def test_application_creation(self):
        """CmdTraceApplication should be creatable."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        assert app is not None

    def test_application_has_name(self):
        """Application should have a name attribute."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        assert app.name == "CmdTrace"

    def test_application_has_version(self):
        """Application should have a version attribute."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        assert app.version == "0.1.0"

    def test_application_has_organization(self):
        """Application should have an organization attribute."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        assert app.organization == "org.cmdtrace"


class TestQMLResources:
    """Test QML resource path resolution."""

    def test_qml_directory_path(self):
        """Application should provide QML directory path."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        qml_path = app.qml_directory

        assert qml_path is not None
        assert isinstance(qml_path, Path)

    def test_main_qml_path(self):
        """Application should provide Main.qml path."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        main_qml = app.main_qml_path

        assert main_qml is not None
        assert str(main_qml).endswith("Main.qml")

    def test_qml_files_exist(self):
        """Required QML files should exist."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()

        # Main.qml should exist
        assert app.main_qml_path.exists(), f"Main.qml not found at {app.main_qml_path}"


class TestDBusIntegration:
    """Test D-Bus service integration with application."""

    def test_application_creates_dbus_service(self):
        """Application should create D-Bus service on initialization."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()

        assert hasattr(app, "dbus_service")
        assert app.dbus_service is not None

    def test_dbus_service_is_session_service(self):
        """D-Bus service should be a SessionService instance."""
        from cmdtrace_kde.application import CmdTraceApplication
        from cmdtrace_kde.dbus.service import SessionService

        app = CmdTraceApplication()

        assert isinstance(app.dbus_service, SessionService)

    def test_application_configures_cli_path(self):
        """Application should allow configuring CLI path."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication(cli_path="/custom/path/cmdtrace")

        assert app.dbus_service.cli_path == "/custom/path/cmdtrace"

    def test_application_configures_timeout(self):
        """Application should allow configuring timeout."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication(timeout=60)

        assert app.dbus_service.timeout == 60


class TestMainEntry:
    """Test main entry point function."""

    def test_main_function_exists(self):
        """main() function should be importable."""
        from cmdtrace_kde.main import main

        assert main is not None
        assert callable(main)

    def test_main_returns_int(self):
        """main() should return an integer exit code."""
        from cmdtrace_kde.main import main

        # Mock the Qt application to prevent actual GUI
        # Create mock objects with proper return values
        mock_app = MagicMock()
        mock_app.exec.return_value = 0

        mock_engine = MagicMock()
        mock_engine.rootObjects.return_value = [MagicMock()]

        # Create mock modules with pre-configured classes
        mock_qtcore = MagicMock()
        mock_qtgui = MagicMock()
        mock_qtgui.QGuiApplication.return_value = mock_app

        mock_qtqml = MagicMock()
        mock_qtqml.QQmlApplicationEngine.return_value = mock_engine

        # Patch at PyQt6 module level since imports are inside main()
        with patch.dict("sys.modules", {
            "PyQt6": MagicMock(),
            "PyQt6.QtCore": mock_qtcore,
            "PyQt6.QtGui": mock_qtgui,
            "PyQt6.QtQml": mock_qtqml,
        }):
            with patch("cmdtrace_kde.main.CmdTraceApplication") as MockCmdTrace:
                mock_cmdtrace = MagicMock()
                mock_cmdtrace.main_qml_path = MagicMock()
                mock_cmdtrace.main_qml_path.exists.return_value = True
                mock_cmdtrace.get_qml_import_paths.return_value = []
                MockCmdTrace.return_value = mock_cmdtrace

                result = main([])

                assert isinstance(result, int)

    def test_main_creates_application(self):
        """main() should create CmdTraceApplication."""
        from cmdtrace_kde.main import main

        with patch.dict("sys.modules", {
            "PyQt6": MagicMock(),
            "PyQt6.QtCore": MagicMock(),
            "PyQt6.QtGui": MagicMock(),
            "PyQt6.QtQml": MagicMock(),
        }):
            mock_app = MagicMock()
            mock_app.exec.return_value = 0

            mock_engine = MagicMock()
            mock_engine.rootObjects.return_value = [MagicMock()]

            with patch("PyQt6.QtGui.QGuiApplication", return_value=mock_app):
                with patch("PyQt6.QtQml.QQmlApplicationEngine", return_value=mock_engine):
                    with patch("cmdtrace_kde.main.CmdTraceApplication") as MockCmdTrace:
                        mock_cmdtrace = MagicMock()
                        mock_cmdtrace.main_qml_path = MagicMock()
                        mock_cmdtrace.main_qml_path.exists.return_value = True
                        mock_cmdtrace.get_qml_import_paths.return_value = []
                        MockCmdTrace.return_value = mock_cmdtrace

                        main([])

                        MockCmdTrace.assert_called_once()


class TestQMLStructure:
    """Test QML file structure and validity."""

    def test_main_qml_has_kirigami_import(self):
        """Main.qml should import Kirigami."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        content = app.main_qml_path.read_text()

        assert "import org.kde.kirigami" in content

    def test_main_qml_has_application_window(self):
        """Main.qml should define Kirigami.ApplicationWindow."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        content = app.main_qml_path.read_text()

        assert "Kirigami.ApplicationWindow" in content

    def test_main_qml_has_title(self):
        """Main.qml should set window title."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        content = app.main_qml_path.read_text()

        assert "title:" in content

    def test_main_qml_has_global_drawer(self):
        """Main.qml should have a globalDrawer for navigation."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()
        content = app.main_qml_path.read_text()

        assert "globalDrawer:" in content


class TestApplicationMetadata:
    """Test application metadata for KDE integration."""

    def test_application_desktop_name(self):
        """Application should provide desktop name for KDE."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()

        assert hasattr(app, "desktop_file_name")
        assert app.desktop_file_name == "org.cmdtrace.kde"

    def test_application_icon_name(self):
        """Application should provide icon name."""
        from cmdtrace_kde.application import CmdTraceApplication

        app = CmdTraceApplication()

        assert hasattr(app, "icon_name")
        assert app.icon_name is not None
