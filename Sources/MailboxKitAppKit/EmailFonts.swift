//
//  EmailFonts.swift
//  MailboxKitAppKit
//

import AppKit

/// Fonts used for rendered email text.
///
/// Helvetica Neue is used rather than the system font: shaping the system
/// font takes a process-wide lock, which serialises layout across threads,
/// and it embeds less compactly in PDFs.
public nonisolated enum EmailFonts {
    public static func regular(_ size: CGFloat) -> NSFont {
        NSFont(name: "HelveticaNeue", size: size) ?? NSFont.systemFont(ofSize: size)
    }

    public static func bold(_ size: CGFloat) -> NSFont {
        NSFont(name: "HelveticaNeue-Bold", size: size) ?? NSFont.boldSystemFont(ofSize: size)
    }

    public static func monospaced(_ size: CGFloat, bold: Bool) -> NSFont {
        NSFont(name: bold ? "Menlo-Bold" : "Menlo-Regular", size: size)
            ?? NSFont.monospacedSystemFont(ofSize: size, weight: bold ? .bold : .regular)
    }
}
