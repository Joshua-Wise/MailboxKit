# Known issues

Current behavior that loses, changes or hides content. None of it is fixed yet.

## Message parsing

- **No BCC in summaries.** `EmailSummary` has no BCC, Reply-To or Message-ID field. Use `MBOXIndexer.headers(of:files:)` to read them.
- **Body limit.** `load` cuts bodies over `maxBodyLength` (3 million by default) and adds a notice. The limit is tested in UTF-16 units but applied in characters, so text with many emoji can get the notice with nothing removed. The notice counts in whole millions, so a limit below one million reads "first 0 million".
- **Dates have no time zone.** `formattedDate` and `shortDate` use the Mac's own time zone and locale and do not say which. A date with no zone is read as UTC. A date that cannot be parsed is returned as written.
- **Search is partial.** `searchBodies` ignores attachments, reads only the first million characters of a body, and searches the HTML source when a message has no plain-text version, so words split by tags are missed.
- **Repeated headers.** `EmailSummary` uses only the first, and cuts values at about 64 KB with no notice. `MBOXIndexer.headers(of:files:)` returns every header in full.
- **Alternative bodies.** Only one version of a `multipart/alternative` message is returned, even if the versions differ.
- **MIME limits.** Parts beyond 5,000 are ignored. Multiparts nested more than 16 deep are returned as raw text.
- **Blank text parts** are dropped, and forwarded messages (`message/rfc822`) are treated as attachments and not opened.

## HTML conversion

None of these leave a notice in the text.

- **Images that cannot be decoded** are replaced by their alt text, or by nothing if there is none. The same goes for remote images, which are never loaded.
- **Alt text over 200 characters** and images smaller than 2 points are dropped.
- **Hidden text** is dropped: `display:none`, `visibility:hidden`, zero size, zero opacity, `max-height:0` and the `hidden` attribute.
- **Skipped elements:** the contents of `svg`, `object`, `iframe`, `select`, `textarea`, `template`, `noembed`, `noframes`, `title` and `head`.
- **Zero-width characters** and soft hyphens are removed.
- **Links** keep only their visible text in the string. The address is in the `unboxedLink` attribute, and only for `http`, `https` and `mailto`.
