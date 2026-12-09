import AppKit

@MainActor
struct TextLayout {
    static let viewport = NSSize(width: 820, height: 620)
    static let inset = NSSize(width: 26, height: 20)

    let storage: NSTextStorage
    let manager = NSLayoutManager()
    let container: NSTextContainer

    init(_ text: NSAttributedString, width: CGFloat) {
        storage = NSTextStorage(attributedString: text)
        container = NSTextContainer(size: NSSize(width: width, height: .greatestFiniteMagnitude))
        container.lineFragmentPadding = 0
        manager.allowsNonContiguousLayout = true
        manager.addTextContainer(container)
        storage.addLayoutManager(manager)
    }

    func drawFirstScreen() throws -> CGContext {
        let size = Self.viewport
        guard let bitmap = CGContext(data: nil, width: Int(size.width), height: Int(size.height),
                                     bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                                     bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
            throw CocoaError(.fileWriteUnknown)
        }
        bitmap.setFillColor(CGColor(gray: 1, alpha: 1))
        bitmap.fill(NSRect(origin: .zero, size: size))
        bitmap.translateBy(x: Self.inset.width, y: size.height - Self.inset.height)
        bitmap.scaleBy(x: 1, y: -1)
        let bounds = NSRect(x: 0, y: 0, width: container.size.width, height: size.height - Self.inset.height)
        let glyphs = manager.glyphRange(forBoundingRect: bounds, in: container)
        NSGraphicsContext.saveGraphicsState()
        defer { NSGraphicsContext.restoreGraphicsState() }
        NSGraphicsContext.current = NSGraphicsContext(cgContext: bitmap, flipped: true)
        NSAppearance(named: .aqua)?.performAsCurrentDrawingAppearance {
            manager.drawBackground(forGlyphRange: glyphs, at: .zero)
            manager.drawGlyphs(forGlyphRange: glyphs, at: .zero)
        }
        return bitmap
    }
}
