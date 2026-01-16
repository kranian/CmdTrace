// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "CmdTraceTUI",
    platforms: [
        .macOS(.v13)
    ],
    products: [
        .executable(name: "cmdtrace-tui", targets: ["CmdTraceTUI"])
    ],
    dependencies: [
        .package(path: "../cmdtrace-cli")
    ],
    targets: [
        .executableTarget(
            name: "CmdTraceTUI",
            dependencies: [
                .product(name: "CmdTraceCore", package: "cmdtrace-cli")
            ]
        )
    ]
)
