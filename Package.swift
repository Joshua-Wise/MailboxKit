// swift-tools-version: 6.2
import PackageDescription

let settings: [SwiftSetting] = [.swiftLanguageMode(.v5), .enableUpcomingFeature("MemberImportVisibility")]

let package = Package(
    name: "MailboxKit",
    platforms: [.macOS(.v13)],
    products: [
        // MBOX indexing and MIME decoding. Foundation only.
        .library(name: "MailboxKit", targets: ["MailboxKit"]),
        // Email HTML to NSAttributedString. Needs AppKit.
        .library(name: "MailboxKitAppKit", targets: ["MailboxKitAppKit"])
    ],
    targets: [
        .target(name: "MailboxKit", swiftSettings: settings),
        .target(name: "MailboxKitAppKit", swiftSettings: settings),
        .testTarget(name: "MailboxKitTests", dependencies: ["MailboxKit"], swiftSettings: settings),
        .testTarget(name: "MailboxKitAppKitTests", dependencies: ["MailboxKitAppKit"], swiftSettings: settings)
    ]
)
