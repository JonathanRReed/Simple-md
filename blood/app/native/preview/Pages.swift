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
    private let ink, paper, link, codeBack: CGColor
    private var y: CGFloat = 0
    private let margin: CGFloat = 40
    private var width: CGFloat { Self.size.width - 2 * margin }

    static func themeColors(dark: Bool) -> (paper: UInt32, ink: UInt32, link: UInt32, codeBack: UInt32) {
        dark ? (0x181614, 0xede7dc, 0x82b4da, 0x201d1a)
             : (0xf9f6f0, 0x1d1b18, 0x26557d, 0xf2ede4)
    }

    private static func rgb(_ hex: UInt32) -> CGColor {
        CGColor(srgbRed: CGFloat((hex >> 16) & 255) / 255,
                green: CGFloat((hex >> 8) & 255) / 255,
                blue: CGFloat(hex & 255) / 255, alpha: 1)
    }

    init(dark: Bool, deadline: DispatchTime) throws {
        self.deadline = deadline
        let c = Self.themeColors(dark: dark)
        ink = Self.rgb(c.ink)
        paper = Self.rgb(c.paper)
        link = Self.rgb(c.link)
        codeBack = Self.rgb(c.codeBack)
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

    func flush(_ block: NSMutableAttributedString, codeBlock: Bool = false) throws {
        if block.length == 0 { return }
        let setter = CTFramesetterCreateWithAttributedString(block)
        let padX: CGFloat = codeBlock ? 12 : 0
        let padY: CGFloat = codeBlock ? 8 : 0
        var start = 0
        while start < block.length {
            if y < margin + 40 { try next() }
            let availH = max(1, y - margin - 2 * padY)
            let rect = CGRect(x: margin + padX, y: margin + padY, width: width - 2 * padX, height: availH)
            let frame = CTFramesetterCreateFrame(setter, CFRange(location: start, length: 0),
                                                CGPath(rect: rect, transform: nil), nil)
            let visible = CTFrameGetVisibleStringRange(frame)
            let count = visible.length
            guard count > 0 else { throw CocoaError(.fileReadCorruptFile) }
            let height = ceil(CTFramesetterSuggestFrameSizeWithConstraints(setter,
                visible, nil, rect.size, nil).height)
            if codeBlock {
                let box = CGRect(x: margin, y: y - height - 2 * padY, width: width, height: height + 2 * padY)
                context.saveGState()
                context.setFillColor(codeBack)
                context.addPath(CGPath(roundedRect: box, cornerWidth: 6, cornerHeight: 6, transform: nil))
                context.fillPath()
                context.restoreGState()
            }
            CTFrameDraw(frame, context)
            start += count
            if start < block.length { try next() }
            else { y -= height + 2 * padY + 14 }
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

    func append(_ words: String, font: NSFont, isLink: Bool = false, to block: NSMutableAttributedString) {
        block.append(NSAttributedString(string: words, attributes: [.font: font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): isLink ? link : ink]))
    }
}
