// swift-tools-version:5.9
// Linux / macOS test package for the platform-independent coverage core. The sources are NOT copied: Sources/CoverageCore is
// a symlink to ../Sources/Coverage, the same files the iOS app target compiles (xcodegen picks them up from Sources/).
import PackageDescription

let package = Package(
    name: "CoverageCore",
    targets: [
        .target(name: "CoverageCore", path: "Sources/CoverageCore"),
        .testTarget(name: "CoverageCoreTests", dependencies: ["CoverageCore"], path: "Tests/CoverageCoreTests"),
    ]
)
