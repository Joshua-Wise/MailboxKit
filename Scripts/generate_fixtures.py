#!/usr/bin/env python3
"""Writes the synthetic MBOX fixtures used by the tests.

Every message is invented here; no real mail is involved. Output is
byte-for-byte reproducible and uses only the Python standard library.

    generate_fixtures.py            write all fixtures and SHA256SUMS
    generate_fixtures.py --check    write the oversized fixtures, then verify
                                    every fixture against SHA256SUMS

Small fixtures are committed. Oversized ones go to Tests/Fixtures/generated/,
which git ignores.
"""
import base64
import hashlib
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "Tests" / "Fixtures"
BIG = ROOT / "generated"
SUMS = ROOT / "SHA256SUMS"
SEPARATOR = "From sender@example.com Mon Jan 15 10:00:00 2024"


# --- building blocks ---------------------------------------------------------

def b(value):
    return value.encode("utf-8") if isinstance(value, str) else value


def png(width, height, rgb):
    """An uncompressed PNG, so the bytes do not depend on the zlib version."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = (b"\0" + bytes(rgb) * width) * height
    blocks = b""
    pieces = [raw[i:i + 65535] for i in range(0, len(raw), 65535)]
    for i, piece in enumerate(pieces):
        blocks += bytes([i == len(pieces) - 1]) + struct.pack("<HH", len(piece), len(piece) ^ 0xFFFF) + piece
    idat = b"\x78\x01" + blocks + struct.pack(">I", zlib.adler32(raw) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def b64(data):
    return base64.encodebytes(b(data))


def headers(subject="Test message", extra=(), date="Mon, 15 Jan 2024 10:00:00 -0600",
            sender="Alex Sender <alex@example.com>", to="Robin Reader <robin@example.com>"):
    lines = []
    if sender is not None:
        lines.append("From: " + sender)
    if to is not None:
        lines.append("To: " + to)
    if subject is not None:
        lines.append("Subject: " + subject)
    if date is not None:
        lines.append("Date: " + date)
    return lines + list(extra)


def message(head, body, separator=SEPARATOR):
    out = b(separator) + b"\n" if separator else b""
    return out + b"\n".join(b(line) for line in head) + b"\n\n" + b(body) + b"\n\n"


def simple(subject, body, ctype="text/plain; charset=utf-8", encoding=None, **kwargs):
    extra = list(kwargs.pop("extra", ()))
    extra.append("Content-Type: " + ctype)
    if encoding:
        extra.append("Content-Transfer-Encoding: " + encoding)
    return message(headers(subject, extra, **kwargs), body)


def part(ctype, body, *extra):
    lines = (["Content-Type: " + ctype] if ctype else []) + list(extra)
    return b"\n".join(b(line) for line in lines) + b"\n\n" + b(body)


def multipart(boundary, parts, close=True):
    out = b"".join(b"--" + b(boundary) + b"\n" + p + b"\n" for p in parts)
    return out + (b"--" + b(boundary) + b"--\n" if close else b"")


def multi(subject, subtype, parts, boundary="outer", close=True, **kwargs):
    return simple(subject, multipart(boundary, parts, close),
                  'multipart/%s; boundary="%s"' % (subtype, boundary), **kwargs)


def nested(subtype, boundary, parts):
    return part('multipart/%s; boundary="%s"' % (subtype, boundary), multipart(boundary, parts))


def html(subject, body, **kwargs):
    return simple(subject, body, "text/html; charset=utf-8", **kwargs)


BASE64 = "Content-Transfer-Encoding: base64"
RED = png(40, 30, (200, 30, 30))
BLUE = png(520, 320, (30, 30, 200))
DOT = png(1, 1, (0, 0, 0))


def attachment(name, ctype, data):
    return part('%s; name="%s"' % (ctype, name), b64(data), BASE64,
                'Content-Disposition: attachment; filename="%s"' % name)


TEXT = part("text/plain; charset=utf-8", "See attached.")


# --- fixtures ----------------------------------------------------------------

def mbox_structure():
    return b"".join([
        simple("First", "Hello.\n\nFrom here on this is body text.\nFrom the desk of Alex\n>From quoted line\n"),
        b(SEPARATOR) + b"\n\n\n",  # nothing between two separators
        simple("Second", "Line one\nLine two   with   spaces\n\n\n\nAfter blank lines\n\ttabbed"),
        message(headers("Separator without a time"), "Body", "From MAILER-DAEMON"),
        simple("Third", "Body has a false separator:\n\nFrom noon to 10:30:00 we meet\nstill going"),
        simple("Empty body", ""),
        message(headers("No blank line after headers") + ["This line is not a header"], "Rest of body"),
        simple("Last", "The end"),
    ])


def headers_fixture():
    return b"".join([
        simple("A subject that is\n folded across\n\tthree lines", "folded",
               to="One <one@example.com>,\n Two <two@example.com>,\n\tThree <three@example.com>"),
        simple("=?UTF-8?Q?Caf=C3=A9_menu?= and =?UTF-8?B?5pel5pys?= =?UTF-8?B?6Kqe?=", "encoded words",
               sender="=?ISO-8859-1?Q?Ren=E9e?= <renee@example.com>"),
        simple("=?UTF-8?B?8J+Y?= =?UTF-8?B?gA==?= split emoji", "character split across words"),
        simple("=?X-UNKNOWN?Q?odd=20charset?= =?broken", "unknown charset"),
        simple("Copies", "cc and bcc", extra=["Cc: Casey <casey@example.com>", "Bcc: Hidden Person <hidden@example.com>",
                                               "Reply-To: other@example.com", "Message-ID: <copies@example.com>"]),
        simple("Duplicate headers", "first wins", extra=["To: Second Recipient <second@example.com>", "Subject: Second subject"]),
        simple(None, "no subject"),
        simple("", "empty subject"),
        simple("No sender or recipient", "x", sender=None, to=None),
        simple("Bare address", "x", sender="<bare@example.com>"),
        simple("Quoted name", "x", sender='"Last, First" <lf@example.com>'),
        simple("Unsafe / file : name? <x> *|", "characters that are illegal in file names"),
        simple("Long " + "subject " * 60, "long subject"),
        message([b"From: caf\xe9@example.com", b"Subject: Raw 8-bit \xe9\xe8", b"Date: Mon, 15 Jan 2024 10:00:00 +0000"], "raw bytes in headers"),
        simple("Huge header", "x", extra=["X-Padding: " + "p" * 70000, "Cc: " + ", ".join("person%04d@example.com" % i for i in range(400))]),
    ])


def dates():
    values = [
        "Mon, 15 Jan 2024 10:00:00 -0600", "Mon, 15 Jan 2024 23:30:00 +0900", "15 Jul 2024 08:05 EDT",
        "Mon, 15 Jan 24 10:00:00 GMT", "Mon, 15 Jan 2024 10:00:00 +0000 (UTC)", "2024-01-15 10:00:00",
        "Sun, 10 Mar 2024 02:30:00 -0600", "Mon, 15 Jan 2024 10:00:00", "Tue, 31 Dec 1985 23:59:60 PST",
        "Mon, 99 Foo 2024 10:00:00 +0000", "yesterday", "Mon Jan 15 10:00:00 2024", None, "",
    ]
    return b"".join(simple("Date %02d" % i, "date: %s" % v, date=v) for i, v in enumerate(values))


def bodies():
    return b"".join([
        simple("Quoted printable", "Caf=C3=A9 is a long line that =\nis soft wrapped =3D and =20trailing =\t\nend=ZZ bad=", encoding="quoted-printable"),
        simple("Base64", b64("Encoded body \u00e9\u00e8 \u65e5\u672c\nsecond line"), encoding="base64"),
        simple("Damaged base64", b"SGVsbG8gd29ybGQsIHRoaXMgaXMg\n!!dHJ1bmNhdGVk IGRhdGE", encoding="base64"),
        simple("UTF-8", "Emoji \U0001F600 \U0001F468\u200D\U0001F469\u200D\U0001F467, \u4e2d\u6587, \u0627\u0644\u0639\u0631\u0628\u064a\u0629, \u05e2\u05d1\u05e8\u05d9\u05ea, zero\u200bwidth"),
        simple("Windows-1252", "\u201cSmart quotes\u201d \u2013 \u20ac5".encode("cp1252"), "text/plain; charset=windows-1252"),
        simple("Latin-1 label", "\u201cmislabelled\u201d caf\u00e9".encode("cp1252"), "text/plain; charset=iso-8859-1"),
        simple("ISO-2022-JP", "\u3053\u3093\u306b\u3061\u306f\u4e16\u754c".encode("iso2022_jp"), "text/plain; charset=iso-2022-jp"),
        simple("KOI8-R", "\u041f\u0440\u0438\u0432\u0435\u0442".encode("koi8_r"), "text/plain; charset=koi8-r"),
        simple("Bad UTF-8", b"good \xff\xfe bad", "text/plain; charset=utf-8"),
        simple("Unknown charset", b"caf\xe9", "text/plain; charset=x-nothing"),
        message(headers("No content type"), "Implied plain text"),
        simple("HTML labelled as plain", "<html><body><b>Bold</b> text</body></html>"),
        simple("Unsupported type", b64(b"\0\1\2binary"), "application/octet-stream", encoding="base64"),
        simple("Whitespace only", " \n\t\n "),
        simple("Long unbroken line", "x" * 5000),
    ])


def multiparts():
    plain = part("text/plain; charset=utf-8", "Plain version")
    rich = part("text/html; charset=utf-8", "<p>HTML <b>version</b></p>")
    invite = part("text/calendar; method=REQUEST", "BEGIN:VCALENDAR\nEND:VCALENDAR")
    deep = part("text/plain; charset=utf-8", "At the bottom")
    for level in range(20):
        deep = nested("mixed", "level%02d" % level, [deep])
    related = nested("related", "rel", [
        part("text/html; charset=utf-8", '<p>Logo: <img src="cid:logo@example.com" alt="Logo"> done</p>'),
        part("image/png", b64(RED), BASE64, "Content-ID: <logo@example.com>", "Content-Disposition: inline"),
    ])
    return b"".join([
        multi("Alternative", "alternative", [plain, rich]),
        multi("Alternative with invite", "alternative", [plain, rich, invite]),
        multi("Alternative plain only", "alternative", [plain]),
        multi("Related", "related", [
            part("text/html; charset=utf-8", '<p>Inline <img src="cid:pic1"> and missing <img src="cid:none" alt="missing picture"></p>'),
            part("image/png", b64(RED), BASE64, "Content-ID: <pic1>")]),
        multi("Mixed, alternative, related", "mixed", [
            nested("alternative", "alt", [plain, related]), attachment("notes.txt", "text/plain", "Notes")]),
        multi("Several bodies", "mixed", [plain, rich, part("text/plain", "Footer text")]),
        multi("Missing closing boundary", "mixed", [plain, part("text/plain", "Runs to the end")], close=False),
        simple("Boundary parameter missing", "--x\n\nraw parts\n--x--", "multipart/mixed"),
        multi("Similar boundaries", "mixed", [plain, nested("mixed", "outer-inner", [part("text/plain", "Inner text")])]),
        simple("Too deep", deep, 'multipart/mixed; boundary="none"'),
        simple("Nested twenty levels", multipart("top", [deep]), 'multipart/mixed; boundary="top"'),
        multi("Image as attachment referenced by cid", "mixed", [
            part("text/html", '<p>See <img src="cid:att1"></p>'),
            part('image/png; name="a.png"', b64(RED), BASE64, "Content-ID: <att1>", 'Content-Disposition: attachment; filename="a.png"')]),
    ])


def html_fixture():
    data_uri = "data:image/png;base64," + base64.b64encode(RED).decode()
    dot_uri = "data:image/png;base64," + base64.b64encode(DOT).decode()
    return b"".join([
        html("Styles", '<h1>Heading one</h1><h2>Two</h2><h3>Three</h3><h5>Five</h5><p><b>bold</b> <i>italic</i> <u>under</u> <s>strike</s> '
             '<code>code</code> <b><i>both</i></b> <small>small</small> <big>big</big> x<sub>2</sub></p>'
             '<p style="color:#c00;font-size:18pt;text-align:center">Styled</p><p style="color:white">White text</p>'
             '<p><font color="blue" size="5">Font tag</font> <span style="font-weight:700;font-family:Courier">mono bold</span></p>'
             '<p align=right>Right</p><pre>pre  formatted\n   text</pre><hr>after rule'),
        html("Links", '<p>Visit <a href="https://example.com/path?a=1&amp;b=2">the site</a>, <a href="mailto:a@example.com">mail</a>, '
             '<a href="javascript:void(0)">script</a>, <a href="https://example.com/with space">space</a>, <a href="/relative">relative</a>.</p>'
             '<p><a href="https://example.com/long">' + "a long link that wraps over several lines " * 8 + "</a></p>"),
        html("Lists", "<ul><li>One<li>Two<ul><li>Nested</li></ul></li></ul><ol start=5><li>Five</li><li><p>Six</p></li></ol><li>Orphan</li><dl><dt>Term<dd>Definition</dl>"),
        html("Quotes", "<div>Reply</div><blockquote>Level one<blockquote>Level two</blockquote></blockquote><div>On Monday, Alex wrote:</div>"),
        html("Data table", "<p>Before</p><table border=1><tr><th>Name<th>Score</tr><tr><td>Ann<td>10</tr><tr><td rowspan=2>Bob</td><td>7</td></tr><tr><td>8</td></tr><tr><td colspan=2>Total</td></tr><tr><td></td><td>&nbsp;</td></tr></table><p>After</p>"),
        html("Wide table", "<table border=1><tr>" + "".join("<td>c%d</td>" % i for i in range(14)) + "</tr></table>"),
        html("Layout table", "<table><tr><td>Left</td><td>Right</td></tr><tr><td>" + "A long cell. " * 10 + "</td><td>Next</td></tr></table><table><tr><td><table border=1><tr><td>inner</td></tr></table></td></tr></table>"),
        html("Hidden content", '<div style="display:none">display none</div><span style="font-size:0">zero size</span><p hidden>hidden attribute</p><p style="visibility:hidden">invisible</p><div style="max-height:0px">clipped</div><p>Visible</p>'),
        html("Skipped elements", "<head><title>Title text</title></head><style>p{color:red}</style><script>var a = '<p>no</p>';</script><svg><text>svg text</text></svg><select><option>option text</option></select><textarea>area text</textarea><object>object text</object><iframe>frame text</iframe><p>Kept</p>"),
        html("Entities", "<p>&amp; &lt;tag&gt; &quot;q&quot; &copy; &euro; &#8212; &#x2014; &#150; &nbsp;&bogus; &amp;amp; AT&T &eacute; &#0; soft&shy;hyphen zero&#8203;width</p>"),
        html("Images", '<p><img src="%s"><img src="%s" width="20"><img src="%s" alt="tiny"><img src="https://example.com/remote.png" alt="Remote picture"><img src="https://example.com/none.png"><img src="data:image/png;base64,AAAA" alt="broken"><img src="x" alt="%s"></p>' % (data_uri, data_uri, dot_uri, "a" * 201)),
        html("Malformed", "<p>Unclosed <b>bold <i>both</p><div>next</b> line</div></table></td>5 < 6 and 7 > 3 <3 <a href='https://example.com>broken quote"),
        html("Comments", "<!-- comment --><p>One</p><!--[if mso]><p>Conditional</p><![endif]--><?xml version='1.0'?><p>Two</p><!DOCTYPE html>"),
        html("Deeply nested", "<div>" * 400 + "deep" + "</div>" * 400),
        html("Breaks", "a<br>b<br><br>c<br><br><br><br>d<p></p><p>e</p><p>&nbsp;</p>f"),
        html("Right to left", '<p dir="rtl">\u05e9\u05dc\u05d5\u05dd \u0645\u0631\u062d\u0628\u0627 mixed</p>'),
        html("Empty HTML", "<html><body></body></html>"),
    ])


def attachments():
    forwarded = "From: inner@example.com\nSubject: Forwarded\n\nInner body"
    return b"".join([
        multi("Text files", "mixed", [TEXT, attachment("notes.txt", "text/plain", "Notes \u00e9"), attachment("data.csv", "text/csv", "a,b\n1,2\n"),
                                      attachment("page.html", "text/html", "<p>raw <b>html</b></p>")]),
        multi("Images", "mixed", [TEXT, attachment("small.png", "image/png", RED), attachment("large.png", "image/png", BLUE)]),
        multi("Corrupt image", "mixed", [TEXT, attachment("broken.png", "image/png", b"not an image"), attachment("after.txt", "text/plain", "still here")]),
        multi("Other files", "mixed", [TEXT, attachment("report.pdf", "application/pdf", b"%PDF-1.4\n%fake\n"), attachment("book.xlsx", "application/vnd.ms-excel", b"PK\3\4fake"),
                                       attachment("invite.ics", "text/calendar", "BEGIN:VCALENDAR\nEND:VCALENDAR")]),
        multi("Forwarded message", "mixed", [TEXT, part("message/rfc822", forwarded)]),
        multi("Same names", "mixed", [TEXT] + [attachment("same.bin", "application/octet-stream", bytes([i])) for i in range(3)]),
        multi("Unnamed", "mixed", [TEXT, part("application/pdf", b64("%PDF"), BASE64), part("image/jpeg", b64("x"), BASE64, "Content-Disposition: attachment"),
                                   part(None, "no type", "Content-Disposition: attachment"), part("application/x-odd", b64("y"), BASE64)]),
        multi("Unsafe names", "mixed", [TEXT, attachment("../../escape.bin", "application/octet-stream", b"1"), attachment("/etc/abs.bin", "application/octet-stream", b"2"),
                                        attachment("..", "application/octet-stream", b"3"), attachment("n" * 300 + ".bin", "application/octet-stream", b"4")]),
        multi("Encoded names", "mixed", [TEXT,
              part("application/octet-stream", b64("5"), BASE64, "Content-Disposition: attachment; filename*=UTF-8''r%C3%A9sum%C3%A9.bin"),
              part("application/octet-stream", b64("6"), BASE64, "Content-Disposition: attachment; filename*0*=UTF-8''long%20; filename*1=name; filename*2*=%C3%A9.bin"),
              part('application/octet-stream; name="=?UTF-8?B?ZMOpasOgLmJpbg==?="', b64("7"), BASE64)]),
        multi("Only an attachment", "mixed", [attachment("alone.bin", "application/octet-stream", b"8")]),
        multi("Inline text with a name", "mixed", [part('text/plain; name="inline.txt"', "Shown in the body", "Content-Disposition: inline"),
                                                   part('text/plain; name="named.txt"', "Named, so an attachment")]),
        multi("Text over the merge limit", "mixed", [TEXT, attachment("long.txt", "text/plain", "0123456789" * 600 + "TAIL-MARKER")]),
        multi("Text at the merge limit", "mixed", [TEXT, attachment("exact.txt", "text/plain", "0123456789" * 500)]),
    ])


def layout():
    rows = "<br>".join("cell line %d" % i for i in range(150))
    return b"".join([
        simple("Several pages", "\n".join("Line %d of a longer message" % i for i in range(200))),
        html("Table row taller than a page", "<p>Before</p><table border=1><tr><th>Head</th></tr><tr><td>%s</td></tr></table><p>After the table</p>" % rows),
        html("Table over several pages", "<table border=1>" + "".join("<tr><td>Row %d</td><td>Value</td></tr>" % i for i in range(120)) + "</table>"),
        html("Tall image", '<p>Above</p><img src="data:image/png;base64,%s"><p>Below</p>' % base64.b64encode(png(60, 1400, (10, 120, 10))).decode()),
    ])


SMALL = {
    "structure.mbox": mbox_structure,
    "structure-crlf.mbox": lambda: mbox_structure().replace(b"\n", b"\r\n"),
    "headers.mbox": headers_fixture,
    "dates.mbox": dates,
    "bodies.mbox": bodies,
    "multipart.mbox": multiparts,
    "multipart-crlf.mbox": lambda: multiparts().replace(b"\n", b"\r\n"),
    "html.mbox": html_fixture,
    "attachments.mbox": attachments,
    "layout.mbox": layout,
    "single-message.mbox": lambda: message(headers("Raw message"), "No separator line at all", None),
    "empty.mbox": lambda: b"",
    "not-mail.mbox": lambda: b"This file is not a mailbox.\nJust text.\n",
}

LINE = "The quick brown fox jumps over the lazy dog, line %07d."


def sparse(characters):
    """HTML text of about this many characters that lays out in few pages:
    runs of spaces collapse, so the size limits are reached cheaply. (Laying
    out thousands of pages of real text takes minutes.)"""
    return "".join("<p>" + LINE % i + "</p>" + " " * 940 + "\n" for i in range(characters // 1000))


def long_body():
    return html("Body over three million", sparse(3_200_000) + "TAIL-MARKER")


def emoji_body():
    # More than 3 million UTF-16 units but fewer than 3 million characters.
    return html("Emoji body", "<p>Start \U0001F600</p><!-- " + "\U0001F600" * 1_550_000 + " --><p>TAIL-MARKER</p>")


def page_limit():
    # One line per page: a number beside an image too tall to share a page.
    # Layout time grows with the square of the page count, so lines are few.
    picture = part("image/png", b64(png(4, 400, (90, 90, 90))), BASE64, "Content-ID: <tall>")
    page = '<img src="cid:tall"> %d<br>'
    return multi("Over three thousand pages", "related", [part("text/html", "".join(page % i for i in range(3_005))), picture])


def search_limit():
    filler = sparse(1_100_000)
    return (html("Marker early", "needle-early" + filler) + html("Marker late", filler + "needle-late")
            + multi("Marker in attachment", "mixed", [TEXT, attachment("n.txt", "text/plain", "needle-attached")])
            + html("Marker split by tags", "<p>needle-<b>split</b></p>")
            + simple("Marker in copy line", "x", extra=["Cc: needle-copy@example.com"]))


def many_messages():
    return b"".join(simple("Message %04d" % i, "Body of message %d\n" % i + "text " * (i % 50)) for i in range(1500))


GENERATED = {
    "long-body.mbox": long_body,
    "emoji-body.mbox": emoji_body,
    "page-limit.mbox": page_limit,
    "search-limit.mbox": search_limit,
    "many-messages.mbox": many_messages,
}


def main():
    check = "--check" in sys.argv[1:]
    BIG.mkdir(parents=True, exist_ok=True)
    sums = {}
    for name, build in SMALL.items():
        path = ROOT / name
        if not check:
            path.write_bytes(build())
        sums[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    for name, build in GENERATED.items():
        path = BIG / name
        path.write_bytes(build())
        sums["generated/" + name] = hashlib.sha256(path.read_bytes()).hexdigest()
    listing = "".join("%s  %s\n" % (digest, name) for name, digest in sorted(sums.items()))
    if check:
        if listing != SUMS.read_text():
            sys.exit("Fixtures do not match SHA256SUMS")
        print("%d fixtures verified" % len(sums))
    else:
        SUMS.write_text(listing)
        print("%d fixtures written" % len(sums))


if __name__ == "__main__":
    main()
