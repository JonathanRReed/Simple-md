import AppKit
import CoreGraphics
import CoreText

struct ThumbnailCard {
    struct Line {
        let text: String
        let isCode: Bool
    }

    static let byteLimit = 64 * 1024
    let title: String
    let lines: [Line]
    let badge: String

    static func read(_ url: URL) throws -> (card: ThumbnailCard, bytesRead: Int) {
        let data = try readRegularFile(url, limit: byteLimit)
        return (parse(String(decoding: data, as: UTF8.self), filename: url.lastPathComponent), data.count)
    }

    static func parse(_ source: String, filename: String) -> ThumbnailCard {
        var rest = source.drop(while: { $0 == "\u{FEFF}" })
        return parse(filename: filename) {
            guard !rest.isEmpty else { return nil }
            if let newline = rest.firstIndex(where: { $0 == "\n" || $0 == "\r" || $0 == "\r\n" }) {
                let line = rest[..<newline]
                rest = rest[rest.index(after: newline)...]
                return String(line)
            }
            let line = rest.trimmingCharacters(in: CharacterSet(charactersIn: "\u{FEFF}"))
            rest = ""
            return line
        }
    }

    static func parse(filename: String, nextLine: () -> String?) -> ThumbnailCard {
        let isMDX = (filename as NSString).pathExtension.lowercased() == "mdx"
        var pending = nextLine()
        var frontmatter = pending?.trimmingCharacters(in: .whitespaces) == "---"
        if frontmatter { pending = nextLine() }
        var fence: Character?
        var fenceLength = 0
        var title: String?
        var lines: [Line] = []
        while let raw = pending, title == nil || lines.count < 24 {
            let trimmed = raw.trimmingCharacters(in: .whitespaces)
            pending = nextLine()
            if frontmatter {
                if trimmed == "---" || trimmed == "..." { frontmatter = false }
                continue
            }
            let marker = trimmed.first
            let markerCount = trimmed.prefix { $0 == marker }.count
            if let activeFence = fence {
                if marker == activeFence && markerCount >= fenceLength &&
                    trimmed.dropFirst(markerCount).trimmingCharacters(in: .whitespaces).isEmpty {
                    fence = nil
                } else if lines.count < 24 {
                    lines.append(Line(text: visible(raw), isCode: true))
                }
                continue
            }
            if (marker == "`" || marker == "~") && markerCount >= 3 {
                fence = marker
                fenceLength = markerCount
                continue
            }
            if isMDX && (trimmed == "import" || trimmed.hasPrefix("import ") ||
                         trimmed == "export" || trimmed.hasPrefix("export ")) { continue }
            if isMDX && trimmed.hasPrefix("<") && trimmed.hasSuffix("/>") { continue }
            if trimmed.isEmpty { continue }

            let hashes = trimmed.prefix { $0 == "#" }.count
            let isATX = (1...6).contains(hashes) &&
                (trimmed.count == hashes || trimmed.dropFirst(hashes).first?.isWhitespace == true)
            let next = pending?.trimmingCharacters(in: .whitespaces) ?? ""
            let isSetext = !next.isEmpty && (next.allSatisfy { $0 == "=" } || next.allSatisfy { $0 == "-" })
            let plain = inlineText(isATX ? replace(trimmed, #"^#{1,6}\s*|\s+#+\s*$"#, "") : trimmed)
            if isSetext { pending = nextLine() }
            if title == nil && (isATX || isSetext) && !plain.isEmpty {
                title = String(plain.prefix(180))
            } else if lines.count < 24 {
                let body = inlineText(replace(isATX ? plain : trimmed,
                    #"^(?:>\s*|[-+*]\s+|\d+[.)]\s+|\[[ xX]\]\s*)+"#, ""))
                if !body.isEmpty { lines.append(Line(text: visible(body), isCode: false)) }
            }
        }
        return ThumbnailCard(title: title ?? String(visible(filename).prefix(180)), lines: lines,
                             badge: isMDX ? "MDX" : "MD")
    }

    private static func replace(_ text: String, _ pattern: String, _ replacement: String) -> String {
        text.replacingOccurrences(of: pattern, with: replacement, options: .regularExpression)
    }

    private static func inlineText(_ text: String) -> String {
        var result = replace(text, #"!?\[([^\]]*)\]\([^)]*\)"#, "$1")
        result = replace(result, #"\[([^\]]+)\]\[[^\]]*\]"#, "$1")
        result = replace(result, #"[*`~]"#, "")
        result = replace(result, #"(?<!\w)_+|_+(?!\w)"#, "")
        return visible(result)
    }

    private static func visible(_ text: String) -> String {
        let scalars = text.unicodeScalars.filter {
            !CharacterSet.controlCharacters.contains($0) || $0 == "\t"
        }
        return String(String(String.UnicodeScalarView(scalars))
            .replacingOccurrences(of: "\t", with: "    ").prefix(512))
    }

    func draw(in context: CGContext, size: CGSize, dark: Bool) {
        let paperColor = CGColor(gray: dark ? 0.14 : 1, alpha: 1)
        let ruleColor = CGColor(gray: dark ? 0.28 : 0.86, alpha: 1)
        let codeColor = CGColor(gray: dark ? 0.19 : 0.96, alpha: 1)
        let badgeColor = dark ? CGColor(red:0.20,green:0.29,blue:0.38,alpha:1)
                              : CGColor(red:0.88,green:0.93,blue:0.98,alpha:1)
        context.saveGState()
        defer { context.restoreGState() }
        // The provider maps the pixel-backed context to the requested point size.
        let scale = min(size.width, size.height) / 512
        context.scaleBy(x: scale, y: scale)
        let width = size.width / scale
        let height = size.height / scale
        let paper = CGRect(x: 14, y: 12, width: width - 28, height: height - 24)
        let shape = CGPath(roundedRect: paper, cornerWidth: 14, cornerHeight: 14, transform: nil)
        context.setShadow(offset: CGSize(width: 0, height: -2), blur: 7,
                          color: CGColor(gray: 0, alpha: 0.12))
        context.setFillColor(paperColor)
        context.addPath(shape)
        context.fillPath()
        context.setShadow(offset: .zero, blur: 0, color: nil)
        context.setStrokeColor(ruleColor)
        context.setLineWidth(1)
        context.addPath(shape)
        context.strokePath()
        context.addPath(shape)
        context.clip()

        let left: CGFloat = 44
        let contentWidth = width - 88
        let badgeRect = CGRect(x: left, y: height - 80, width: badge == "MDX" ? 57 : 46, height: 28)
        context.setFillColor(badgeColor)
        context.addPath(CGPath(roundedRect: badgeRect, cornerWidth: 6, cornerHeight: 6, transform: nil))
        context.fillPath()
        let ink = CGColor(gray: dark ? 0.94 : 0.11, alpha: 1)
        context.setFillColor(ink)
        let badgeFont = CTFontCreateWithName("AvenirNext-Bold" as CFString, 16, nil)
        let line = CTLineCreateWithAttributedString(attributed(badge, font: badgeFont))
        let bounds = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
        context.textMatrix = .identity
        context.textPosition = CGPoint(x: badgeRect.midX - bounds.midX, y: badgeRect.midY - bounds.midY)
        CTLineDraw(line, context)
        let titleFont = CTFontCreateWithName("Charter-Bold" as CFString, 34, nil)
        let titleFrame = CTFramesetterCreateWithAttributedString(attributed(title, font: titleFont))
        let measured = CTFramesetterSuggestFrameSizeWithConstraints(titleFrame, CFRange(), nil,
            CGSize(width: contentWidth, height: 1000), nil)
        let titleHeight = min(82, ceil(measured.height) + 4)
        let rule = height - 112 - titleHeight
        drawFrame(titleFrame, rect: CGRect(x: left, y: rule + 17, width: contentWidth, height: titleHeight),
                  context: context)
        context.setStrokeColor(ruleColor)
        context.move(to: CGPoint(x: left, y: rule))
        context.addLine(to: CGPoint(x: width - left, y: rule))
        context.strokePath()

        var top = rule - 22
        for line in lines {
            guard top > 54 else { break }
            let font = CTFontCreateWithName((line.isCode ? "Menlo-Regular" : "Charter-Roman") as CFString,
                                            line.isCode ? 15 : 18, nil)
            let string = attributed(line.text, font: font)
            let framesetter = CTFramesetterCreateWithAttributedString(string)
            var fit = CFRange()
            let textWidth = contentWidth - (line.isCode ? 16 : 0)
            let measured = CTFramesetterSuggestFrameSizeWithConstraints(
                framesetter, CFRange(location: 0, length: 0), nil,
                CGSize(width: textWidth, height: 10_000), &fit)
            let available = top - 48
            let lineHeight: CGFloat = line.isCode ? 22 : 25
            let blockHeight = min(ceil(measured.height / lineHeight) * lineHeight + 4, available)
            guard blockHeight >= lineHeight else { break }
            if line.isCode {
                context.setFillColor(codeColor)
                context.fill(CGRect(x: left, y: top - blockHeight, width: contentWidth, height: blockHeight))
            }
            let rect = CGRect(x: left + (line.isCode ? 8 : 0), y: top - blockHeight,
                              width: textWidth, height: blockHeight)
            context.setFillColor(ink)
            drawFrame(framesetter, rect: rect, context: context)
            top -= blockHeight + (line.isCode ? 0 : 8)
        }
    }

    private func attributed(_ text: String, font: CTFont) -> NSAttributedString {
        NSAttributedString(string: text, attributes: [
            NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTForegroundColorFromContextAttributeName as String): true
        ])
    }

    private func drawFrame(_ framesetter: CTFramesetter, rect: CGRect, context: CGContext) {
        context.saveGState()
        context.clip(to: rect)
        context.textMatrix = .identity
        let frame = CTFramesetterCreateFrame(framesetter, CFRange(location: 0, length: 0),
                                             CGPath(rect: rect, transform: nil), nil)
        CTFrameDraw(frame, context)
        context.restoreGState()
    }
}
