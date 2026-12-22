import AppKit
import XCTest
import MailboxKitAppKit

final class HTMLConverterTests: XCTestCase {
    private func convert(_ html: String, _ context: HTMLRenderContext = HTMLRenderContext()) -> NSAttributedString {
        HTMLConverter.attributedString(from: html, context: context)
    }

    func testBlocksListsAndEntities() {
        XCTAssertEqual(convert("<p>One</p><p>Two &amp; &#8212;</p>").string, "One\n\nTwo & —")
        XCTAssertEqual(convert("<ol start=5><li>Five<li>Six</ol>").string, "5.\u{A0}Five\n6.\u{A0}Six")
    }

    func testStylesAndLinks() {
        let text = convert("<b>Bold</b> <a href='https://example.com/a?b=1&amp;c=2'>link</a>")
        XCTAssertEqual((text.attribute(.font, at: 0, effectiveRange: nil) as? NSFont)?.fontName, "HelveticaNeue-Bold")
        XCTAssertEqual(text.attribute(.unboxedLink, at: 6, effectiveRange: nil) as? URL, URL(string: "https://example.com/a?b=1&c=2"))
    }

    func testTablesBecomeTextBlocksUnlessDisabled() {
        func blocks(_ context: HTMLRenderContext) -> Int {
            let text = convert("<table border=1><tr><td>A</td><td>B</td></tr></table>", context)
            return (text.attribute(.paragraphStyle, at: 0, effectiveRange: nil) as? NSParagraphStyle)?.textBlocks.count ?? 0
        }
        var flat = HTMLRenderContext()
        flat.allowTables = false
        XCTAssertEqual(blocks(HTMLRenderContext()), 1)
        XCTAssertEqual(blocks(flat), 0)
    }

    func testRemoteImagesAreNotFetched() {
        XCTAssertEqual(convert("<img src='https://example.com/a.png' alt='Logo'>").string, "[Logo]")
    }

    func testHiddenAndSkippedContent() {
        XCTAssertEqual(convert("<div style='display:none'>x</div><script>y</script><p>Kept</p>").string, "Kept")
    }
}
