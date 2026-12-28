import AppKit
import CoreText

// Draw only text and decoded pixels. The PDF has no document actions,
// embedded files, links, or external image references.
final class Pages {
    static let size = CGSize(width: 660, height: 900)
    static let limit = 8 * 1024 * 1024
    private let data = NSMutableData()
    private let context: CGContext
    private let deadline: DispatchTime
    private let ink, paper: CGColor
    private var y: CGFloat = 0
    private let margin: CGFloat = 40
    private var width: CGFloat { Self.size.width - 2 * margin }

    init(dark: Bool, deadline: DispatchTime) throws {
        self.deadline = deadline
        ink = CGColor(gray: dark ? 0.94 : 0.11, alpha: 1)
        paper = CGColor(gray: dark ? 0.13 : 1, alpha: 1)
        var bounds = CGRect(origin: .zero, size: Self.size)
        guard let sink = CGDataConsumer(data: data),
              let pdf = CGContext(consumer: sink, mediaBox: &bounds, nil) else { throw CocoaError(.fileWriteUnknown) }
        context = pdf
        begin()
    }

    private func begin() {
        context.beginPDFPage(nil)
        context.setFillColor(paper)
        context.fill(CGRect(origin: .zero, size: Self.size))
        context.setFillColor(ink)
        context.textMatrix = .identity
        y = Self.size.height - margin
    }

    private func next() throws {
        context.endPDFPage()
        guard data.length <= Self.limit, DispatchTime.now() < deadline else { throw CocoaError(.fileReadTooLarge) }
        begin()
    }

    // Read separates sections by 1.8 times the heading size. The preceding
    // paragraph or image has already left its usual 14 points below it.
    func beforeHeading(size: CGFloat) {
        if y < Self.size.height - margin { y -= size * 1.8 - 14 }
    }

    func flush(_ block: NSMutableAttributedString) throws {
        if block.length == 0 { return }
        let setter = CTFramesetterCreateWithAttributedString(block)
        var start = 0
        while start < block.length {
            if y < margin + 40 { try next() }
            let rect = CGRect(x: margin, y: margin, width: width, height: y - margin)
            let frame = CTFramesetterCreateFrame(setter, CFRange(location: start, length: 0),
                                                CGPath(rect: rect, transform: nil), nil)
            let count = CTFrameGetVisibleStringRange(frame).length
            guard count > 0 else { throw CocoaError(.fileReadCorruptFile) }
            CTFrameDraw(frame, context)
            start += count
            if start < block.length { try next() }
            else {
                let height = CTFramesetterSuggestFrameSizeWithConstraints(setter,
                    CTFrameGetVisibleStringRange(frame), nil, rect.size, nil).height
                y -= ceil(height) + 14
            }
        }
        block.mutableString.setString("")
    }

    func draw(_ image: CGImage) throws {
        let w = CGFloat(image.width), h = CGFloat(image.height)
        let scale = min(1, width / w, 480 / h)
        if y - h * scale < margin { try next() }
        y -= h * scale
        context.draw(image, in: CGRect(x: margin, y: y, width: w * scale, height: h * scale))
        y -= 14
    }

    func finish() throws -> Data {
        context.endPDFPage()
        context.closePDF()
        guard data.length <= Self.limit else { throw CocoaError(.fileReadTooLarge) }
        return data as Data
    }

    func append(_ words: String, font: NSFont, to block: NSMutableAttributedString) {
        block.append(NSAttributedString(string: words, attributes: [.font: font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): ink]))
    }
}
