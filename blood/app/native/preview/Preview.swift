import AppKit
import QuickLookUI
import UniformTypeIdentifiers

@objc(BloodPreview)
final class BloodPreview: QLPreviewProvider, QLPreviewingController {
    func providePreview(for request: QLFilePreviewRequest,
                        completionHandler handler: @escaping (QLPreviewReply?, Error?) -> Void) {
        do { handler(try Self.reply(request.fileURL), nil) }
        catch { handler(nil, error) }
    }

    static func reply(_ url: URL) throws -> QLPreviewReply {
        let data = try render(url)
        return QLPreviewReply(dataOfContentType: .rtf, contentSize: CGSize(width: 800, height: 600)) { _ in data }
    }

    static func render(_ url: URL) throws -> Data {
        guard url.isFileURL else { throw CocoaError(.fileReadUnsupportedScheme) }
        let fd = open(url.path, O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW | O_NOCTTY)
        guard fd >= 0 else { throw CocoaError(.fileReadNoPermission) }
        let file = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        defer { try? file.close() }
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == S_IFREG else {
            throw CocoaError(.fileReadUnsupportedScheme)
        }
        let limit = 512 * 1024
        let data = try file.read(upToCount: limit+1) ?? Data()
        guard !data.contains(0) else { throw CocoaError(.fileReadCorruptFile) }
        let source = String(decoding: data.prefix(limit), as: UTF8.self)
        let parsed = try AttributedString(markdown: source, options: .init(allowsExtendedAttributes: false,
            interpretedSyntax: .full, failurePolicy: .returnPartiallyParsedIfPossible))
        // Copy only characters and font choices. Never pass through a link,
        // attachment, authored style or HTML to the preview service.
        let body = NSMutableAttributedString()
        var block: Int?
        for run in parsed.runs {
            let intent = run.presentationIntent?.components.first
            if block != intent?.identity && body.length > 0 { body.append(NSAttributedString(string: "\n\n")) }
            block = intent?.identity
            let inline = run.inlinePresentationIntent ?? []
            var font = NSFont.systemFont(ofSize: 15, weight: inline.contains(.stronglyEmphasized) ? .bold : .regular)
            if inline.contains(.emphasized) { font = NSFontManager.shared.convert(font, toHaveTrait: .italicFontMask) }
            if inline.contains(.code) { font = NSFont.monospacedSystemFont(ofSize: 13, weight: .regular) }
            switch intent?.kind {
            case .header(let level): font = NSFont.boldSystemFont(ofSize: max(16, 28-CGFloat(level)*2))
            case .codeBlock: font = NSFont.monospacedSystemFont(ofSize: 13, weight: .regular)
            default: break
            }
            let words = String(parsed[run.range].characters)
            body.append(NSAttributedString(string: words, attributes: [.font:font]))
        }
        if data.count > limit { body.append(NSAttributedString(string: "\n\n…")) }
        return try body.data(from: NSRange(location: 0, length: body.length), documentAttributes: [.documentType:NSAttributedString.DocumentType.rtf])
    }
}
