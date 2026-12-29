import AppKit
import QuickLookUI
import UniformTypeIdentifiers

@objc(BloodPreview)
final class BloodPreview: QLPreviewProvider, QLPreviewingController {
    struct Result {
        let type: UTType
        let data: Data
    }

    func providePreview(for request: QLFilePreviewRequest,
                        completionHandler handler: @escaping (QLPreviewReply?, Error?) -> Void) {
        do { handler(try Self.reply(request.fileURL), nil) }
        catch { handler(nil, error) }
    }

    static func reply(_ url: URL) throws -> QLPreviewReply {
        let dark = NSAppearance.currentDrawing().bestMatch(from:[.aqua, .darkAqua]) == .darkAqua
        let result = try render(url, dark: dark)
        return QLPreviewReply(dataOfContentType: result.type, contentSize: Pages.size) { _ in result.data }
    }

    // A synchronous system parser or decoder may still be working at the
    // deadline. Never queue more documents behind one that has timed out.
    private static let free = DispatchSemaphore(value: 1)
    private final class Work: @unchecked Sendable {
        let done = DispatchSemaphore(value: 0)
        var data: Data?
    }

    static func render(_ url: URL, dark: Bool, deadline: DispatchTime = .now() + .milliseconds(1500),
                       draw: @escaping (PreviewSource, URL, Bool, DispatchTime) throws -> Data = pdf) throws -> Result {
        let source = try PreviewSource.read(url)
        guard !source.invalidUtf8, DispatchTime.now() < deadline, free.wait(timeout: .now()) == .success
            else { return fallback(source) }
        let work = Work()
        DispatchQueue.global(qos: .userInitiated).async {
            defer { free.signal(); work.done.signal() }
            work.data = try? draw(source, url, dark, deadline)
        }
        guard work.done.wait(timeout: deadline) == .success,
              let data = work.data, data.count <= Pages.limit else { return fallback(source) }
        return Result(type: .pdf, data: data)
    }

    // Literal UTF-8 has no markup to escape, even when the note begins with a tag.
    static func fallback(_ source: PreviewSource) -> Result {
        let limit = 192 * 1024
        let notice = source.invalidUtf8 ? "Invalid UTF-8 bytes appear as replacement characters.\n\n" : ""
        let clipped = source.truncated || source.text.utf8.count + notice.utf8.count > limit
        let suffix = clipped ? "\n\n… (truncated)" : ""
        var bytes = Data(notice.utf8)
        bytes.append(contentsOf:source.text.utf8.prefix(limit - bytes.count - suffix.utf8.count))
        while String(data: bytes, encoding: .utf8) == nil { bytes.removeLast() }
        bytes.append(contentsOf: suffix.utf8)
        return Result(type: .utf8PlainText, data: bytes)
    }

    // Foundation marks raw HTML blocks as a single run. Keep their text
    // without constructing a tree or interpreting attributes.
    private static func visibleText(_ html: String) -> String {
        var text = ""
        var tag = false
        var quote: Character?
        for ch in html {
            if !tag {
                if ch == "<" { tag = true }
                else { text.append(ch) }
            } else if ch == quote { quote = nil }
            else if quote == nil {
                if ch == ">" { tag = false }
                else if ch == "\"" || ch == "'" { quote = ch }
            }
        }
        guard !tag else { return html }
        // Decode once after removing markup so an escaped tag stays visible.
        return text.replacingOccurrences(of: "&lt;", with: "<")
            .replacingOccurrences(of: "&gt;", with: ">")
            .replacingOccurrences(of: "&quot;", with: "\"")
            .replacingOccurrences(of: "&#39;", with: "'")
            .replacingOccurrences(of: "&amp;", with: "&")
    }

    private static func headingSize(_ level: Int) -> CGFloat { max(18, 34-CGFloat(level)*4) }

    static func pdf(_ source: PreviewSource, _ url: URL, _ dark: Bool, _ deadline: DispatchTime) throws -> Data {
        let body = source.body(mdx: url.pathExtension.lowercased() == "mdx")
        let parsed = try AttributedString(markdown: body, options: .init(allowsExtendedAttributes: false,
            interpretedSyntax: .full, failurePolicy: .throwError))
        let pages = try Pages(dark: dark, deadline: deadline)
        var pictures = Pictures(folder: url.deletingLastPathComponent(), dark: dark, deadline: deadline)
        let block = NSMutableAttributedString()
        var last: Int?
        var lastCode = false
        for run in parsed.runs {
            guard DispatchTime.now() < deadline else { throw CocoaError(.fileReadTooLarge) }
            let intents = run.presentationIntent?.components ?? []
            let intent = intents.first
            if last != intent?.identity {
                try pages.flush(block, codeBlock: lastCode)
                if case .header(let level) = intent?.kind {
                    pages.beforeHeading(size: headingSize(level))
                }
                last = intent?.identity
                if case .codeBlock = intent?.kind { lastCode = true } else { lastCode = false }
                for part in intents {
                    if case .listItem = part.kind { pages.append("•  ", font: .systemFont(ofSize: 17), to: block) }
                }
            }
            if let imageURL = run.imageURL, pictures.hidden(imageURL) { continue }
            if let imageURL = run.imageURL, let image = pictures.image(imageURL) {
                try pages.flush(block, codeBlock: lastCode)
                try pages.draw(image)
                continue
            }
            let inline = run.inlinePresentationIntent ?? []
            if inline.contains(.inlineHTML) { continue }
            var font = NSFont.systemFont(ofSize: 17, weight: inline.contains(.stronglyEmphasized) ? .bold : .regular)
            if inline.contains(.emphasized) {
                let traits = font.fontDescriptor.symbolicTraits.union(.italic)
                font = NSFont(descriptor: font.fontDescriptor.withSymbolicTraits(traits), size: font.pointSize) ?? font
            }
            if inline.contains(.code) { font = NSFont.monospacedSystemFont(ofSize: 15, weight: .regular) }
            switch intent?.kind {
            case .header(let level): font = NSFont.boldSystemFont(ofSize: headingSize(level))
            case .codeBlock: font = NSFont.monospacedSystemFont(ofSize: 15, weight: .regular)
            default: break
            }
            let words = String(parsed[run.range].characters)
            let isLink = run.link != nil
            if inline.contains(.blockHTML) {
                let text = visibleText(words).trimmingCharacters(in: .whitespacesAndNewlines)
                if !text.isEmpty { pages.append(text, font: font, isLink: isLink, to: block) }
            } else { pages.append(words, font: font, isLink: isLink, to: block) }
        }
        if source.truncated { pages.append("\n… (truncated)", font: .systemFont(ofSize: 15), to: block) }
        if parsed.characters.isEmpty && !source.text.isEmpty { throw CocoaError(.fileReadCorruptFile) }
        try pages.flush(block, codeBlock: lastCode)
        return try pages.finish()
    }
}
