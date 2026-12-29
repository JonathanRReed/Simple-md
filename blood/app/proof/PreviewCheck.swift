import AppKit
import PDFKit
import QuickLookUI

@main struct PreviewCheck {
    static func main() throws {
        let folder = URL(fileURLWithPath: CommandLine.arguments[1]).resolvingSymlinksInPath()
        let file = folder.appendingPathComponent("KeepThisNamePrivate.md")
        try limits(file)
        try images(folder)
        try cards(file)
        try document(file)
        try themeContrast(file)
        for (i, sample) in samples.enumerated() {
            let url = folder.appendingPathComponent(sample.0)
            try Data(sample.1.utf8).write(to: url)
            let (card, _) = try ThumbnailCard.read(url)
            for dark in [false, true] {
                let result = try BloodPreview.render(url, dark: dark)
                precondition(result.type == .pdf, sample.0)
                let doc = PDFDocument(data: result.data)!
                let page = doc.page(at: 0)!
                precondition(page.annotations.isEmpty && doc.pageCount == 1)
                let text = doc.string!
                if i == 0 { precondition(text.contains("barn owls") && !text.contains("**")) }
                if i == 1 { precondition(text.contains("Sow the peas") && !text.contains("tags:") && !text.contains("import Seed")) }
                if i == 2 { precondition(text.contains("forecast") && !text.contains("weather.md")) }
                if i == 5 { precondition(!text.contains("Swatches") && text.contains("marks the river")) }
                try picture("preview-\(i)-\(dark)", size: CGSize(width:660,height:440)) { context in
                    context.translateBy(x:0,y:440-Pages.size.height)
                    page.draw(with:.mediaBox, to:context)
                }
                let size = CGSize(width:384,height:384)
                if i == 3 {
                    let plain = ThumbnailCard(title:card.title,lines:card.lines.map {
                        ThumbnailCard.Line(text:$0.text,isCode:false)
                    },badge:card.badge)
                    try picture("plain-\(dark)",size:size) { plain.draw(in:$0,size:size,dark:dark) }
                }
                try picture("card-\(i)-\(dark)", size:size) { card.draw(in:$0,size:size,dark:dark) }
            }
            _ = try BloodPreview.reply(url)
        }
        print("Six light and dark previews and cards passed")
    }

    static func document(_ file: URL) throws {
        let raw = "# *Heading*\n\nA **bold** [link](https://example.invalid) and 雪.\n\n![plot](https://example.invalid/image)\n\n<a href=\"next.md\">Next</a>"
        try Data(raw.utf8).write(to:file)
        let result = try BloodPreview.render(file,dark:false)
        let doc = PDFDocument(data:result.data)!
        precondition(doc.string!.contains("A bold link and 雪.") && !doc.string!.contains("example.invalid"))
        precondition(doc.string!.contains("Next") && !doc.string!.contains("next.md"))
        precondition(doc.page(at:0)!.annotations.isEmpty)
        let catalog = doc.documentRef!.catalog!
        var entry: CGPDFObjectRef?
        precondition(!CGPDFDictionaryGetObject(catalog, "OpenAction", &entry))
        precondition(!CGPDFDictionaryGetObject(catalog, "AA", &entry))
        precondition(!CGPDFDictionaryGetObject(doc.page(at:0)!.pageRef!.dictionary!, "AA", &entry))
        let nested = String(repeating:"<span>",count:520) + "Inside" + String(repeating:"</span>",count:520)
        try Data(("# Same\n\n# Same\n\n# Same-1\n\n" + nested).utf8).write(to:file)
        let flat = try BloodPreview.render(file,dark:false)
        let text = PDFDocument(data:flat.data)?.string ?? ""
        precondition(text.contains("Inside") && !text.contains("<span>"))
        precondition(text.components(separatedBy:"Same").count == 4)
        // The PDF contains flat text runs. The old app capped an HTML tree at 512.
        for depth in [511, 512, 513, 6000] {
            let deep = String(repeating: "<div>", count: depth) + "keep &amp; safe"
                + String(repeating: "</div>", count: depth)
            try Data(("Before\n\n" + deep + "\n\nAfter").utf8).write(to: file)
            let result = try BloodPreview.render(file, dark: false)
            precondition(result.type == .pdf)
            let page = PDFDocument(data: result.data)!.page(at: 0)!
            let words = page.string!.split(whereSeparator: { $0.isWhitespace }).joined(separator: " ")
            precondition(words == "Before keep & safe After", "Depth \(depth) gave \(words.prefix(80))")
            precondition(page.annotations.isEmpty)
        }
        let variants = "![Day](paint.dat#gh-light-mode-only)\n\n![Night](paint.dat#gh-dark-mode-only)\n\nCaption"
        try Data(variants.utf8).write(to:file)
        for dark in [false,true] {
            let variant = try BloodPreview.render(file,dark:dark)
            let page = PDFDocument(data:variant.data)!.page(at:0)!
            precondition(page.string?.trimmingCharacters(in:.whitespacesAndNewlines) == "Caption")
            let resources = page.pageRef!.dictionary!
            var dictionary: CGPDFDictionaryRef?
            precondition(CGPDFDictionaryGetDictionary(resources, "Resources", &dictionary))
            var images: CGPDFDictionaryRef?
            precondition(CGPDFDictionaryGetDictionary(dictionary!, "XObject", &images))
            precondition(CGPDFDictionaryGetCount(images!) == 1)
        }
        let long = (1...120).map { "Entry \($0)." }.joined(separator:"\n\n")
        try Data(long.utf8).write(to:file)
        let many = try BloodPreview.render(file,dark:false)
        let pages = PDFDocument(data:many.data)!
        precondition(pages.pageCount > 1 && pages.string!.contains("Entry 120."))
        print("Static links, nested text, repeated headings and pagination passed")
    }

    static func luminance(_ hex: UInt32) -> Double {
        let channels = [Double((hex >> 16) & 255) / 255.0, Double((hex >> 8) & 255) / 255.0, Double(hex & 255) / 255.0]
        let lin = channels.map { $0 <= 0.04045 ? $0 / 12.92 : pow(($0 + 0.055) / 1.055, 2.4) }
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    }

    static func contrast(_ a: UInt32, _ b: UInt32) -> Double {
        let l1 = luminance(a), l2 = luminance(b)
        return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
    }

    static func themeContrast(_ file: URL) throws {
        // Verify Editorial default theme AA contrast on both page and code surfaces,
        // and verify rendered PDFs actually draw the theme paper, code surface and link ink.
        let note = "Read the [guide](https://example.invalid/guide) first.\n\n```sh\necho \"hello\"\n```\n"
        try Data(note.utf8).write(to: file)
        for dark in [false, true] {
            let c = Pages.themeColors(dark: dark)
            precondition(c.paper == (dark ? 0x181614 : 0xf9f6f0))
            precondition(c.ink == (dark ? 0xede7dc : 0x1d1b18))
            precondition(c.link == (dark ? 0x82b4da : 0x26557d))
            precondition(c.codeBack == (dark ? 0x201d1a : 0xf2ede4))
            precondition(contrast(c.ink, c.paper) >= 4.5)
            precondition(contrast(c.link, c.paper) >= 4.5)
            precondition(contrast(c.ink, c.codeBack) >= 4.5)
            precondition(contrast(c.link, c.codeBack) >= 4.5)
            let result = try BloodPreview.render(file, dark: dark)
            let page = PDFDocument(data: result.data)!.page(at: 0)!
            let w = Int(Pages.size.width), h = Int(Pages.size.height)
            var buf = [UInt8](repeating: 0, count: w * h * 4)
            let ctx = CGContext(data: &buf, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                space: CGColorSpace(name: CGColorSpace.sRGB)!,
                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            page.draw(with: .mediaBox, to: ctx)
            func close(_ r: UInt8, _ g: UInt8, _ b: UInt8, _ hex: UInt32, _ tol: Int) -> Bool {
                abs(Int(r) - Int((hex >> 16) & 255)) <= tol &&
                abs(Int(g) - Int((hex >> 8) & 255)) <= tol &&
                abs(Int(b) - Int(hex & 255)) <= tol
            }
            var paperPx = 0, codePx = 0, linkPx = 0
            for idx in stride(from: 0, to: buf.count, by: 4) {
                let r = buf[idx], g = buf[idx + 1], b = buf[idx + 2]
                if close(r, g, b, c.paper, 3) { paperPx += 1 }
                else if close(r, g, b, c.codeBack, 4) { codePx += 1 }
                else if (dark ? Int(b) - Int(r) >= 40 : Int(b) - Int(r) >= 30) { linkPx += 1 }
            }
            precondition(paperPx > 100000, "missing paper background \(dark)")
            precondition(codePx > 5000, "missing code surface \(dark)")
            precondition(linkPx > 20, "missing link tint \(dark)")
        }
        print("Quick Look default themes, code surfaces, link tint and AA contrast passed")
    }

    static func limits(_ file: URL) throws {
        precondition(mkfifo(file.path, 0o600) == 0)
        precondition((try? PreviewSource.read(file)) == nil && (try? ThumbnailCard.read(file)) == nil)
        try FileManager.default.removeItem(at:file)
        precondition((try? PreviewSource.read(file.deletingLastPathComponent())) == nil)
        precondition((try? PreviewSource.read(URL(string:"https://example.invalid")!)) == nil)
        try Data([0]).write(to:file)
        precondition((try? BloodPreview.render(file,dark:false)) == nil)
        try Data([0xff]).write(to:file)
        let bad = try PreviewSource.read(file)
        precondition(bad.invalidUtf8)
        let invalid = try BloodPreview.render(file,dark:false)
        let notice = String(decoding:invalid.data,as:UTF8.self)
        precondition(notice.hasPrefix("Invalid UTF-8") && notice.hasSuffix("�") && !notice.contains("KaTeX"))
        let utf8 = Data("雪".utf8)
        try (Data(repeating:65,count:4194303)+utf8).write(to:file)
        let clipped = try PreviewSource.read(file)
        precondition(clipped.truncated && !clipped.invalidUtf8 && clipped.text.utf8.count == 4194303)
        let fallback = BloodPreview.fallback(clipped)
        precondition(fallback.data.count <= 196608 && String(decoding:fallback.data,as:UTF8.self).hasSuffix("(truncated)"))
        let literal = Data("<b>Literal & {value}</b>".utf8)
        try literal.write(to:file)
        let failed = try BloodPreview.render(file,dark:false) { _,_,_,_ in throw CocoaError(.fileReadUnknown) }
        precondition(failed.type == .utf8PlainText && failed.data == literal)
        let exact = try BloodPreview.render(file,dark:false) { _,_,_,_ in Data(count:8388608) }
        precondition(exact.type == .pdf && exact.data.count == 8388608)
        let large = try BloodPreview.render(file,dark:false) { _,_,_,_ in Data(count:8388609) }
        precondition(large.data == literal)
        precondition(large.type == .utf8PlainText)
        let now = DispatchTime.now()
        let timeout = try BloodPreview.render(file,dark:false) { _,_,_,deadline in
            let budget = deadline.uptimeNanoseconds - now.uptimeNanoseconds
            precondition((1_500_000_000...1_550_000_000).contains(budget))
            Thread.sleep(forTimeInterval:2)
            return Data()
        }
        precondition(timeout.data == literal && DispatchTime.now() < now + .milliseconds(1950))
        Thread.sleep(forTimeInterval:0.6)
        print("Regular files, UTF-8, byte limits, timeout and plain source passed")
    }

    static func images(_ folder: URL) throws {
        let file = folder.appendingPathComponent("paint.dat")
        let path = URL(string:"paint.dat")!
        let now = DispatchTime.now()
        let deadline = now + .seconds(10)
        var pictures = Pictures(folder:folder,dark:false,deadline:deadline)
        for ext in ["png","jpeg","gif","webp"] {
            let data = try Data(contentsOf:folder.appendingPathComponent(ext))
            try data.write(to:file)
            precondition(pictures.image(path) != nil, ext)
        }
        precondition(pictures.image(file) == nil)
        precondition(pictures.image(path,now:deadline - .milliseconds(100)) == nil)
        precondition(pictures.image(path,now:deadline - .milliseconds(101)) != nil)
        precondition(pictures.image(URL(string:"paint.dat#gh-dark-mode-only")!) == nil)
        precondition(pictures.image(URL(string:"paint.dat#gh-light-mode-only")!) != nil)
        var dark = Pictures(folder:folder,dark:true,deadline:deadline)
        precondition(dark.image(URL(string:"paint.dat#gh-light-mode-only")!) == nil)
        precondition(dark.image(URL(string:"paint.dat#gh-dark-mode-only")!) != nil)
        try Data("This is text.".utf8).write(to:file)
        precondition(pictures.image(path) == nil)
        let png = try Data(contentsOf:folder.appendingPathComponent("png"))
        var big = png
        big.count = 2097153
        try big.write(to:file)
        precondition(pictures.image(path) == nil)
        big.removeLast()
        try big.write(to:file)
        pictures = Pictures(folder:folder,dark:false,deadline:deadline)
        precondition(pictures.image(path) != nil && pictures.image(path) != nil && pictures.bytes == 0)
        try png.write(to:file)
        precondition(pictures.image(path) == nil)
        pictures = Pictures(folder:folder,dark:false,deadline:deadline)
        precondition(pictures.image(URL(string:"large")!) != nil && pictures.pixels == 0)
        precondition(pictures.image(path) == nil)
        print("Detected types, byte and pixel budgets, theme and time reserve passed")
    }

    static func cards(_ file: URL) throws {
        let text = "---\ntitle: Skip\n---\nimport Foo\nexport const x = 1\n# **Map**\n> - [x] [Hill](here)\n~~~\n\tcode\n~~~"
        let card = ThumbnailCard.parse(text,filename:"test.MDX")
        precondition(card.title == "Map" && card.badge == "MDX" && card.lines.map(\.text) == ["Hill","    code"])
        precondition(card.lines.map(\.isCode) == [false,true])
        let headings = ThumbnailCard.parse("#\n## North\n\n# South",filename:"note.md")
        precondition(headings.title == "North")
        let setext = ThumbnailCard.parse("West\n---\n\n# East",filename:"note.md")
        precondition(setext.title == "West")
        let title = String(repeating:"x",count:1024)
        let notes = ThumbnailCard.parse(title+"\n===\n"+String(repeating:"\(title)\n",count:30),filename:"note.md")
        precondition(notes.title.count == 180 && notes.badge == "MD")
        precondition(notes.lines.count == 24 && notes.lines.allSatisfy { $0.text.count == 512 })
        try (Data(repeating:65,count:65536)+Data("\n# Hidden".utf8)).write(to:file)
        let (large,count) = try ThumbnailCard.read(file)
        precondition(count == 65536 && large.title == "KeepThisNamePrivate.md")
        print("Thumbnail limits, title, metadata, labels, code and fallback passed")
    }
}
