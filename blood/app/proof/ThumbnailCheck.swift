import AppKit
import Foundation

@main struct ThumbnailCheck {
    static func main() throws {
        let folder = URL(fileURLWithPath: CommandLine.arguments[1]).resolvingSymlinksInPath()
        let picDir = CommandLine.arguments[2]
        let file = folder.appendingPathComponent("KeepThisNamePrivate.md")
        try cards(file)
        let t0 = ProcessInfo.processInfo.systemUptime
        for (i, sample) in samples.enumerated() {
            let url = folder.appendingPathComponent(sample.0)
            try Data(sample.1.utf8).write(to: url)
            let (card, _) = try ThumbnailCard.read(url)
            for dark in [false, true] {
                let size = CGSize(width: 384, height: 384)
                let buf = try renderAndSave("\(picDir)/card-\(i)-\(dark).png", size: size) {
                    card.draw(in: $0, size: size, dark: dark)
                }
                checkContrast(buf, w: 768, rect: (73, 83, 128, 115), minSpan: 80, label: "badge \(i) \(dark)")
                checkContrast(buf, w: 768, rect: (66, 140, 700, 258), minSpan: 80, label: "title \(i) \(dark)")
                checkContrast(buf, w: 768, rect: (66, 250, 700, 656), minSpan: 80, label: "excerpt \(i) \(dark)")
                if i == 3 {
                    let plain = ThumbnailCard(title: card.title, lines: card.lines.map {
                        ThumbnailCard.Line(text: $0.text, isCode: false)
                    }, badge: card.badge)
                    let pbuf = try renderAndSave("\(picDir)/plain-\(dark).png", size: size) {
                        plain.draw(in: $0, size: size, dark: dark)
                    }
                    precondition(!differs(buf, pbuf, w: 768, rect: (70, 80, 700, 260)), "header differed \(dark)")
                    precondition(differs(buf, pbuf, w: 768, rect: (85, 300, 680, 665)), "missing code style \(dark)")
                }
            }
        }
        let elapsed = (ProcessInfo.processInfo.systemUptime - t0) * 1000.0
        print(String(format: "Six light and dark thumbnail cards + pixel checks passed (12 renders in %.1f ms, %.2f ms/card)", elapsed, elapsed / 12.0))
    }

    static func renderAndSave(_ path: String, size: CGSize, draw: (CGContext) -> Void) throws -> [UInt8] {
        let w = Int(size.width) * 2
        let h = Int(size.height) * 2
        var buf = [UInt8](repeating: 0, count: w * h * 4)
        let context = CGContext(data: &buf, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
            space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        context.scaleBy(x: 2, y: 2)
        draw(context)
        let rep = NSBitmapImageRep(cgImage: context.makeImage()!)
        try rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: path))
        return buf
    }

    static func checkContrast(_ buf: [UInt8], w: Int, rect: (Int, Int, Int, Int), minSpan: Int, label: String) {
        var lo = 255, hi = 0
        for y in rect.1..<rect.3 {
            for x in rect.0..<rect.2 {
                let idx = (y * w + x) * 4
                let luma = (Int(buf[idx]) * 299 + Int(buf[idx + 1]) * 587 + Int(buf[idx + 2]) * 114) / 1000
                if luma < lo { lo = luma }
                if luma > hi { hi = luma }
            }
        }
        precondition(hi - lo > minSpan, "Low contrast in \(label): \(lo)..\(hi)")
    }

    static func differs(_ a: [UInt8], _ b: [UInt8], w: Int, rect: (Int, Int, Int, Int)) -> Bool {
        for y in rect.1..<rect.3 {
            for x in rect.0..<rect.2 {
                let idx = (y * w + x) * 4
                if a[idx] != b[idx] || a[idx + 1] != b[idx + 1] || a[idx + 2] != b[idx + 2] {
                    return true
                }
            }
        }
        return false
    }

    static func cards(_ file: URL) throws {
        let text = "---\ntitle: Skip\n---\nimport Foo\nexport const x = 1\n# **Map**\n> - [x] [Hill](here)\n~~~\n\tcode\n~~~"
        let card = ThumbnailCard.parse(text, filename: "test.MDX")
        precondition(card.title == "Map" && card.badge == "MDX" && card.lines.map(\.text) == ["Hill", "    code"])
        precondition(card.lines.map(\.isCode) == [false, true])
        let headings = ThumbnailCard.parse("#\n## North\n\n# South", filename: "note.md")
        precondition(headings.title == "North")
        let setext = ThumbnailCard.parse("West\n---\n\n# East", filename: "note.md")
        precondition(setext.title == "West")
        let title = String(repeating: "x", count: 1024)
        let notes = ThumbnailCard.parse(title + "\n===\n" + String(repeating: "\(title)\n", count: 30), filename: "note.md")
        precondition(notes.title.count == 180 && notes.badge == "MD")
        precondition(notes.lines.count == 24 && notes.lines.allSatisfy { $0.text.count == 512 })
        try (Data(repeating: 65, count: 65536) + Data("\n# Hidden".utf8)).write(to: file)
        let (large, count) = try ThumbnailCard.read(file)
        precondition(count == 65536 && large.title == "KeepThisNamePrivate.md")
    }
}
