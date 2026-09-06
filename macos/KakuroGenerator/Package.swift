// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "KakuroGenerator",
    platforms: [
        .macOS(.v13)
    ],
    targets: [
        .executableTarget(
            name: "KakuroGenerator",
            path: "Sources/KakuroGenerator"
        )
    ]
)
