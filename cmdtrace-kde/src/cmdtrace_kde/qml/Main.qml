// CmdTrace KDE - Main QML Window
// Copyright (c) 2026 kranian
// SPDX-License-Identifier: MIT

import QtQuick 2.15
import QtQuick.Controls 2.15 as Controls
import QtQuick.Layouts 1.15
import org.kde.kirigami 2.20 as Kirigami

/**
 * Main application window for CmdTrace KDE.
 *
 * Provides primary user interface with:
 * - Global navigation drawer
 * - Session list view
 * - Session detail view
 * - Search functionality
 */
Kirigami.ApplicationWindow {
    id: root

    // Window properties
    title: qsTr("CmdTrace - Claude Session Manager")
    minimumWidth: 800
    minimumHeight: 600
    width: 1200
    height: 800

    // Global drawer for navigation
    globalDrawer: Kirigami.GlobalDrawer {
        id: globalDrawer

        title: qsTr("CmdTrace")
        titleIcon: "utilities-terminal"
        bannerVisible: true
        modal: Kirigami.Settings.isMobile

        actions: [
            Kirigami.Action {
                text: qsTr("Sessions")
                icon.name: "view-list-details"
                onTriggered: {
                    pageStack.clear()
                    pageStack.push(sessionsPageComponent)
                }
            },
            Kirigami.Action {
                text: qsTr("Search")
                icon.name: "search"
                onTriggered: {
                    pageStack.clear()
                    pageStack.push(searchPageComponent)
                }
            },
            Kirigami.Action {
                text: qsTr("Dashboard")
                icon.name: "view-statistics"
                onTriggered: {
                    pageStack.clear()
                    pageStack.push(dashboardPageComponent)
                }
            },
            Kirigami.Action {
                separator: true
            },
            Kirigami.Action {
                text: qsTr("Settings")
                icon.name: "configure"
                onTriggered: {
                    pageStack.clear()
                    pageStack.push(settingsPageComponent)
                }
            },
            Kirigami.Action {
                text: qsTr("About")
                icon.name: "help-about"
                onTriggered: {
                    aboutDialog.open()
                }
            }
        ]
    }

    // Context drawer for page-specific actions
    contextDrawer: Kirigami.ContextDrawer {
        id: contextDrawer
    }

    // Initial page
    Component.onCompleted: {
        pageStack.push(sessionsPageComponent)
    }

    // Page components
    Component {
        id: sessionsPageComponent

        Kirigami.ScrollablePage {
            title: qsTr("Sessions")

            actions: [
                Kirigami.Action {
                    text: qsTr("Refresh")
                    icon.name: "view-refresh"
                    onTriggered: {
                        // TODO: Refresh session list via D-Bus
                        console.log("Refresh sessions")
                    }
                }
            ]

            Kirigami.PlaceholderMessage {
                anchors.centerIn: parent
                width: parent.width - (Kirigami.Units.largeSpacing * 4)
                text: qsTr("Loading sessions...")
                explanation: qsTr("Connecting to cmdtrace service")
                icon.name: "view-list-details"
            }
        }
    }

    Component {
        id: searchPageComponent

        Kirigami.ScrollablePage {
            title: qsTr("Search Sessions")

            header: Controls.TextField {
                id: searchField
                placeholderText: qsTr("Search sessions...")
                Layout.fillWidth: true

                onAccepted: {
                    // TODO: Search via D-Bus
                    console.log("Search:", text)
                }
            }

            Kirigami.PlaceholderMessage {
                anchors.centerIn: parent
                width: parent.width - (Kirigami.Units.largeSpacing * 4)
                text: qsTr("Enter search query")
                explanation: qsTr("Search by content, project, or tags")
                icon.name: "search"
            }
        }
    }

    Component {
        id: dashboardPageComponent

        Kirigami.ScrollablePage {
            title: qsTr("Dashboard")

            Kirigami.PlaceholderMessage {
                anchors.centerIn: parent
                width: parent.width - (Kirigami.Units.largeSpacing * 4)
                text: qsTr("Usage Dashboard")
                explanation: qsTr("Token usage and session statistics")
                icon.name: "view-statistics"
            }
        }
    }

    Component {
        id: settingsPageComponent

        Kirigami.ScrollablePage {
            title: qsTr("Settings")

            Kirigami.FormLayout {
                Layout.fillWidth: true

                Controls.TextField {
                    Kirigami.FormData.label: qsTr("CLI Path:")
                    text: "cmdtrace"
                    placeholderText: qsTr("Path to cmdtrace executable")
                }

                Controls.SpinBox {
                    Kirigami.FormData.label: qsTr("Timeout (seconds):")
                    value: 30
                    from: 5
                    to: 300
                }
            }
        }
    }

    // About dialog
    Kirigami.AboutPage {
        id: aboutDialog
        visible: false

        aboutData: {
            "displayName": qsTr("CmdTrace"),
            "productName": "cmdtrace-kde",
            "version": "0.1.0",
            "shortDescription": qsTr("Claude Session Manager"),
            "licenses": [{"name": "MIT"}],
            "copyrightStatement": "Copyright (c) 2026 kranian",
            "desktopFileName": "org.cmdtrace.kde"
        }
    }
}
