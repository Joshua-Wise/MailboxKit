# MailboxKit

Swift code for reading MBOX files and the mail inside them. It is the parsing part of [Unboxed](https://github.com/Joshua-Wise/UnboxedApp), a macOS app that converts MBOX archives to PDF.

- **MailboxKit** indexes memory-mapped MBOX files and decodes messages: MIME structure, transfer encodings, character sets, encoded headers, attachments and dates. It imports only Foundation.
- **MailboxKitAppKit** converts email HTML to `NSAttributedString` without WebKit. It runs on any thread and never loads remote content.

Requires macOS 13 or later and Swift 6.2 or later. No other dependencies.

```swift
import MailboxKit

let file = try MappedFile(url: url)
let index = try MBOXIndexer.index(file: file, fileIndex: 0, firstID: 1, preferHTML: true,
                                  progress: { _, _ in }, cancel: CancelFlag())
for summary in index.emails {
    let email = MBOXIndexer.load(summary, files: [file], options: .init(loadAttachmentData: true))
    print(summary.subject, email.plainText.count, email.attachments.map(\.filename))
}
```

Bodies and attachments are decoded only when you call `load`, so memory use follows the number of messages, not the size of the file.

## API

| Module | Type | Use |
|---|---|---|
| MailboxKit | `MappedFile` | Opens a file as read-only mapped memory |
| MailboxKit | `MBOXIndexer` | `index` lists the messages, `load` decodes one, `headers` returns all of its headers, `searchBodies` finds text in bodies |
| MailboxKit | `EmailSummary` | Subject, sender, recipients, date, attachment names and position in the file |
| MailboxKit | `ParsedEmail`, `BodySegment`, `EmailAttachment` | A decoded message |
| MailboxKit | `EmailHeader` | One header, as written and decoded |
| MailboxKit | `TextDecoding` | Decodes bytes in a named character set |
| MailboxKit | `CancelFlag`, `MBOXError` | Cancellation and errors |
| MailboxKitAppKit | `HTMLConverter`, `HTMLRenderContext` | Email HTML to `NSAttributedString` |
| MailboxKitAppKit | `EmailFonts` | The fonts used for the converted text |

The API may change between minor versions until 1.0.

## Installation

```swift
.package(url: "https://github.com/Joshua-Wise/MailboxKit.git", exact: "0.2.0")
```

## Known issues

Some content is shortened or left out by design or by omission. Read [KNOWN_ISSUES.md](KNOWN_ISSUES.md) before relying on complete output.

## Tests

`swift test` runs against synthetic MBOX files in `Tests/Fixtures`. `python3 Scripts/generate_fixtures.py` recreates them; add `--check` to verify them and write the oversized ones that are not committed.

## License

MIT. See [LICENSE](LICENSE).
