// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "NativeReader",
    platforms: [.macOS(.v13)],
    dependencies: [
        .package(url: "https://github.com/swiftlang/swift-cmark.git", exact: "0.9.0"),
    ],
    targets: [
        .executableTarget(name: "NativeReader", dependencies: [
            .product(name: "cmark-gfm", package: "swift-cmark"),
            .product(name: "cmark-gfm-extensions", package: "swift-cmark"),
        ]),
        .testTarget(name: "NativeReaderTests", dependencies: ["NativeReader"]),
    ]
)
