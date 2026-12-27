import Foundation
import XCTest
@testable import MailboxKit

final class ParsingTests: XCTestCase {
    private func open(_ name: String) throws -> (file: MappedFile, result: IndexResult) {
        let fixtures = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Fixtures")
        let file = try MappedFile(url: fixtures.appendingPathComponent(name))
        return (file, try MBOXIndexer.index(file: file, fileIndex: 0, firstID: 1, preferHTML: true, progress: { _, _ in }, cancel: CancelFlag()))
    }

    private func load(_ subject: String, in name: String, _ options: MBOXIndexer.LoadOptions = .init(loadAttachmentData: true)) throws -> ParsedEmail {
        let (file, result) = try open(name)
        let summary = try XCTUnwrap(result.emails.first { $0.subject == subject }, subject)
        return MBOXIndexer.load(summary, files: [file], options: options)
    }

    func testMessageBoundaries() throws {
        for name in ["structure.mbox", "structure-crlf.mbox"] {
            let (_, result) = try open(name)
            XCTAssertEqual(result.skipped, 1, name)
            XCTAssertEqual(result.emails.map(\.subject), [
                "First", "Second", "Separator without a time", "Third", "(No Subject)",
                "Empty body", "No blank line after headers", "Last"
            ], name)
        }
        XCTAssertEqual(try open("single-message.mbox").result.emails.count, 1)
        XCTAssertThrowsError(try open("empty.mbox"))
        XCTAssertThrowsError(try open("not-mail.mbox"))
    }

    func testHeaders() throws {
        let emails = try open("headers.mbox").result.emails
        XCTAssertEqual(emails[0].subject, "A subject that is folded across three lines")
        XCTAssertEqual(emails[1].subject, "Café menu and 日本語")
        XCTAssertEqual(emails[1].from, "Renée <renee@example.com>")
        XCTAssertEqual(emails[2].subject, "😀 split emoji")
        XCTAssertEqual(emails.first { $0.subject == "Copies" }?.cc, "Casey <casey@example.com>")
        XCTAssertEqual(emails.first { $0.subject == "Duplicate headers" }?.to, "Robin Reader <robin@example.com>")
        XCTAssertEqual(emails.first { $0.subject == "Quoted name" }?.senderName, "Last, First")
    }

    func testAllHeaders() throws {
        let (file, result) = try open("headers.mbox")
        func headers(_ subject: String) throws -> [EmailHeader] {
            let summary = try XCTUnwrap(result.emails.first { $0.subject.hasPrefix(subject) }, subject)
            return MBOXIndexer.headers(of: summary, files: [file])
        }
        func values(_ name: String, _ subject: String) throws -> [String] {
            try headers(subject).filter { $0.name == name }.map(\.value)
        }
        // Order is kept, names are lowercased and nothing is left out.
        XCTAssertEqual(try headers("Copies").map(\.name),
                       ["from", "to", "subject", "date", "cc", "bcc", "reply-to", "message-id", "content-type"])
        XCTAssertEqual(try values("message-id", "Copies"), ["<copies@example.com>"])
        XCTAssertEqual(try values("bcc", "Copies"), ["Hidden Person <hidden@example.com>"])
        // Repeated headers are all returned.
        XCTAssertEqual(try values("to", "Duplicate headers"), ["Robin Reader <robin@example.com>", "Second Recipient <second@example.com>"])
        XCTAssertEqual(try values("subject", "Duplicate headers"), ["Duplicate headers", "Second subject"])
        // Folded lines are joined; encoded words stay encoded until asked for.
        XCTAssertEqual(try values("subject", "A subject that is"), ["A subject that is folded across three lines"])
        let encoded = try XCTUnwrap(headers("Café menu").first { $0.name == "subject" })
        XCTAssertTrue(encoded.value.hasPrefix("=?UTF-8?Q?"))
        XCTAssertEqual(encoded.decodedValue, "Café menu and 日本語")
        // Long values are not cut.
        XCTAssertEqual(try values("x-padding", "Huge header").first?.count, 70_000)
        // A summary from a file that was not passed in has no headers.
        XCTAssertEqual(MBOXIndexer.headers(of: result.emails[0], files: []), [])
    }

    func testHeadersWithCRLF() throws {
        let (file, result) = try open("structure-crlf.mbox")
        XCTAssertEqual(MBOXIndexer.headers(of: result.emails[0], files: [file]).map(\.name), ["from", "to", "subject", "date", "content-type"])
    }

    func testDates() throws {
        let dates = try open("dates.mbox").result.emails.map(\.date)
        XCTAssertEqual(dates[0], Date(timeIntervalSince1970: 1_705_334_400))
        XCTAssertEqual(dates[1], Date(timeIntervalSince1970: 1_705_329_000))
        XCTAssertNil(dates[9])
        XCTAssertNil(dates[10])
    }

    func testCharsetsAndTransferEncodings() throws {
        func text(_ subject: String) throws -> String {
            try load(subject, in: "bodies.mbox").plainText.trimmingCharacters(in: .whitespacesAndNewlines)
        }
        XCTAssertEqual(try text("Base64"), "Encoded body éè 日本\nsecond line")
        XCTAssertEqual(try text("Windows-1252"), "“Smart quotes” – €5")
        XCTAssertEqual(try text("Latin-1 label"), "“mislabelled” café")
        XCTAssertEqual(try text("ISO-2022-JP"), "こんにちは世界")
        XCTAssertEqual(try text("KOI8-R"), "Привет")
        XCTAssertTrue(try text("Quoted printable").hasPrefix("Café is a long line that is soft wrapped ="))
    }

    func testMultipartSelection() throws {
        for name in ["multipart.mbox", "multipart-crlf.mbox"] {
            XCTAssertEqual(try load("Alternative", in: name).segments.map(\.isHTML), [true], name)
            XCTAssertEqual(try load("Alternative", in: name, .init(preferHTML: false)).segments.map(\.text), ["Plain version"], name)
            XCTAssertEqual(try load("Several bodies", in: name).segments.count, 3, name)
            XCTAssertEqual(try load("Missing closing boundary", in: name).segments.count, 2, name)
            let mixed = try load("Mixed, alternative, related", in: name)
            XCTAssertEqual(Array(mixed.inlineImages.keys), ["logo@example.com"], name)
            XCTAssertEqual(mixed.attachments.map(\.filename), ["notes.txt"], name)
        }
    }

    func testAttachments() throws {
        XCTAssertEqual(try load("Encoded names", in: "attachments.mbox").attachments.map(\.filename), ["résumé.bin", "long nameé.bin", "déjà.bin"])
        XCTAssertEqual(try load("Unnamed", in: "attachments.mbox").attachments.map(\.filename),
                       ["attachment-1.pdf", "attachment-2.jpg", "attachment-3.txt", "attachment-4.bin"])
        XCTAssertEqual(try load("Text over the merge limit", in: "attachments.mbox").attachments.first?.data.count, 6011)
    }

    func testBodyLimit() throws {
        let text = try load("Several pages", in: "layout.mbox", .init(maxBodyLength: 100)).plainText
        XCTAssertTrue(text.contains("[Content truncated:"))
        XCTAssertFalse(text.contains("Line 199"))
    }

    func testSearch() throws {
        let (file, result) = try open("bodies.mbox")
        let found = MBOXIndexer.searchBodies(query: "CAFE", in: result.emails, files: [file], cancel: CancelFlag())
        XCTAssertEqual(found, Set(result.emails.filter { ["Quoted printable", "Latin-1 label", "Unknown charset"].contains($0.subject) }.map(\.id)))
    }
}
