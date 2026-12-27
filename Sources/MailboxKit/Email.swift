//
//  Email.swift
//  MailboxKit
//
//  Email data models
//
//  `EmailSummary` is the lightweight record kept for every message in an
//  MBOX file (headers plus the byte range of the message). Bodies and
//  attachments are only decoded on demand into a `ParsedEmail`, so memory use
//  scales with the number of messages rather than the size of the file.
//

import Foundation

public nonisolated struct EmailAttachment: Sendable {
    public var filename: String
    public var mimeType: String
    public var charset: String?
    public var data: Data

    public init(
        filename: String,
        mimeType: String,
        charset: String?,
        data: Data
    ) {
        self.filename = filename
        self.mimeType = mimeType
        self.charset = charset
        self.data = data
    }

    public var isText: Bool { mimeType.hasPrefix("text/") }
    public var isImage: Bool { mimeType.hasPrefix("image/") }
    public var canMergeIntoPDF: Bool { isText || isImage }
}

public nonisolated struct EmailSummary: Identifiable, Sendable {
    /// Unique, 1-based position across every file opened in this session.
    public let id: Int
    /// Which opened file the message lives in.
    public let fileIndex: Int
    /// Byte range of the message (including its "From " separator line).
    public let offset: Int
    public let length: Int

    public var subject: String
    public var from: String
    public var to: String
    public var cc: String?
    public var date: Date?
    public var dateString: String
    public var attachments: [String]
    public var sourceFile: String

    public init(
        id: Int,
        fileIndex: Int,
        offset: Int,
        length: Int,
        subject: String,
        from: String,
        to: String,
        cc: String?,
        date: Date?,
        dateString: String,
        attachments: [String],
        sourceFile: String
    ) {
        self.id = id
        self.fileIndex = fileIndex
        self.offset = offset
        self.length = length
        self.subject = subject
        self.from = from
        self.to = to
        self.cc = cc
        self.date = date
        self.dateString = dateString
        self.attachments = attachments
        self.sourceFile = sourceFile
    }

    public var index: Int { id }
}

nonisolated extension EmailSummary {
    private static let fullDateFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateFormat = "yyyy-MM-dd HH:mm:ss"
        return formatter
    }()

    private static let shortDateFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter
    }()

    public var formattedDate: String {
        guard let date = date else { return dateString }
        return Self.fullDateFormatter.string(from: date)
    }

    public var shortDate: String {
        guard let date = date else {
            return dateString.count >= 10 ? String(dateString.prefix(10)) : dateString
        }
        return Self.shortDateFormatter.string(from: date)
    }

    /// Display name from a `Name <email@example.com>` style address.
    public var senderName: String {
        guard let open = from.firstIndex(of: "<") else { return from }
        let name = from[..<open]
            .trimmingCharacters(in: .whitespaces)
            .trimmingCharacters(in: CharacterSet(charactersIn: "\""))
        if !name.isEmpty { return name }
        let rest = from[from.index(after: open)...]
        if let close = rest.firstIndex(of: ">") { return String(rest[..<close]) }
        return String(rest)
    }

    /// A placeholder used for the filename preview in Settings.
    public static var sample: EmailSummary {
        EmailSummary(
            id: 1, fileIndex: 0, offset: 0, length: 0,
            subject: "Sample Subject",
            from: "sender@example.com",
            to: "recipient@example.com",
            cc: nil,
            date: Date(),
            dateString: "",
            attachments: [],
            sourceFile: "sample"
        )
    }
}

/// One header field of a message.
public nonisolated struct EmailHeader: Sendable, Equatable {
    /// Lowercased field name, such as `message-id`.
    public var name: String
    /// The value as written, with folded lines joined.
    public var value: String

    public init(name: String, value: String) {
        self.name = name
        self.value = value
    }

    /// The value with RFC 2047 encoded words decoded.
    public var decodedValue: String { EncodedWords.decode(value) }
}

/// One displayable piece of a message body.
public nonisolated struct BodySegment: Sendable {
    public var isHTML: Bool
    public var text: String

    public init(
        isHTML: Bool,
        text: String
    ) {
        self.isHTML = isHTML
        self.text = text
    }
}

/// A fully decoded message, produced on demand from an `EmailSummary`.
public nonisolated struct ParsedEmail: Sendable {
    public var summary: EmailSummary
    public var segments: [BodySegment]
    /// Decoded attachments. Empty unless attachment data was requested.
    public var attachments: [EmailAttachment]
    /// Images referenced from the HTML body by Content-ID.
    public var inlineImages: [String: Data]

    public init(
        summary: EmailSummary,
        segments: [BodySegment],
        attachments: [EmailAttachment],
        inlineImages: [String: Data]
    ) {
        self.summary = summary
        self.segments = segments
        self.attachments = attachments
        self.inlineImages = inlineImages
    }

    public var plainText: String {
        segments.map(\.text).joined(separator: "\n")
    }
}
