import Foundation
import CoreGraphics
import ImageIO

@main
struct PreviewTests {
    static func main() throws {
        let bundlePath = CommandLine.arguments[1]
        guard let bundle = Bundle(path: bundlePath) else { fatalError("Missing packaged preview bundle") }
        func render(_ source: PreviewSource, _ path: String) throws -> String {
            try StaticRenderer(bundle: bundle).html(source: source, filePath: path)
        }
        let directory = URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let file = directory.appendingPathComponent("fixture.md")
        func read(_ bytes: Data) throws -> PreviewSource {
            try bytes.write(to: file)
            return try PreviewSource.read(file)
        }
        let coldMdx = try read(Data("---\ntitle: MDX\n---\nimport Widget from \"./widget.js\"\n\n# An inert MDX page\n\n<Widget onClick={() => alert(\"never\")} />\n".utf8))
        let coldMdxHTML = try render(coldMdx, file.path + "x")
        precondition(coldMdxHTML.contains("mdx-component") && coldMdxHTML.contains("Widget"))
        let empty = try read(Data())
        precondition(empty.text.isEmpty && empty.bytesRead == 0 && !empty.truncated && !empty.invalidUtf8)
        let invalid = try read(Data([0x61, 0xff, 0x62]))
        precondition(invalid.text == "a\u{fffd}b" && invalid.invalidUtf8)
        let exact = try read(Data(repeating: 0x61, count: PreviewSource.byteLimit))
        precondition(exact.bytesRead == PreviewSource.byteLimit && !exact.truncated)
        let large = try read(Data(repeating: 0x61, count: PreviewSource.byteLimit + 100))
        precondition(large.bytesRead == PreviewSource.byteLimit && large.truncated)
        for scalar in ["é", "€", "😀"] {
            for split in 1..<scalar.utf8.count {
                var bytes = Data(repeating: 0x61, count: PreviewSource.byteLimit - split)
                bytes.append(contentsOf: (scalar + "tail").utf8)
                let clipped = try read(bytes)
                precondition(clipped.truncated && !clipped.invalidUtf8 && !clipped.text.contains("\u{fffd}"), "UTF-8 truncation split")
                precondition(clipped.bytesRead == PreviewSource.byteLimit)
            }
        }
        for tail in [[UInt8(0xe0), 0x80, 0x80], [0xf0, 0x9f, 0x41]] {
            let split = 2
            var bytes = Data(repeating: 0x61, count: PreviewSource.byteLimit - split)
            bytes.append(contentsOf: tail)
            let result = try read(bytes)
            precondition(result.truncated && result.invalidUtf8 && result.text.hasSuffix("\u{fffd}"), "Malformed boundary must remain invalid")
        }
        let fifo = directory.appendingPathComponent("blocked.png")
        precondition(mkfifo(fifo.path, 0o600) == 0, "Could not create FIFO fixture")
        do {
            _ = try PreviewSource.readRegularFile(fifo, limit: 2)
            fatalError("A FIFO was read as a regular file")
        } catch { }
        let fifoSource = try read(Data("![pipe](blocked.png)".utf8))
        let fifoHTML = try render(fifoSource, file.path)
        precondition(fifoHTML.contains("Image unavailable: pipe"), "FIFO must produce an image placeholder")
        let fixturePixels = 3072
        let bitmap = CGContext(data: nil, width: fixturePixels, height: fixturePixels, bitsPerComponent: 8,
                               bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                               bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let raster = bitmap.makeImage()!
        for name in ["one.png", "two.png"] {
            let target = directory.appendingPathComponent(name)
            let writer = CGImageDestinationCreateWithURL(target as CFURL, "public.png" as CFString, 1, nil)!
            CGImageDestinationAddImage(writer, raster, nil)
            precondition(CGImageDestinationFinalize(writer), "Could not write image fixture")
        }
        let pictures = try read(Data("![one](one.png)\n\n![two](two.png)".utf8))
        let pictureHTML = try render(pictures, file.path)
        precondition(pictureHTML.contains("data:image/png;base64,"), "First image must fit the pixel budget")
        precondition(pictureHTML.components(separatedBy: "data:image/png;base64,").count == 2, "Second image exceeds the total pixel budget")
        precondition(pictureHTML.contains("Image unavailable: one") != pictureHTML.contains("Image unavailable: two"),
                     "Exactly one image must show a placeholder")
        let repeatedImage = directory.appendingPathComponent("repeated.png")
        var paddedPng = try Data(contentsOf: directory.appendingPathComponent("one.png"))
        paddedPng.append(Data(repeating: 0, count: 1_572_864 - paddedPng.count))
        try paddedPng.write(to: repeatedImage)
        let repeatedPictures = try read(Data((1...5).map { "![repeated \($0)](repeated.png)" }.joined(separator: "\n\n").utf8))
        let repeatedHTML = StaticRenderer.preview(source: repeatedPictures, filePath: file.path, bundle: bundle)
        let embeddedImages = repeatedHTML.components(separatedBy: "data:image/png;base64,").count - 1
        let missingImages = repeatedHTML.components(separatedBy: "Image unavailable: repeated").count - 1
        let summary = "Repeated image preview: \(repeatedHTML.utf8.count) bytes, \(embeddedImages) embedded, \(missingImages) placeholders, source fallback: \(repeatedHTML.contains("Preview unavailable"))"
        FileHandle.standardError.write(Data((summary + "\n").utf8))
        guard embeddedImages == 3, missingImages == 2, repeatedHTML.utf8.count <= StaticRenderer.outputLimit else {
            throw NSError(domain: "Repeated images exceeded the preview budget", code: 1)
        }
        let expansion = try read(Data(repeating: 0x26, count: PreviewSource.byteLimit + 1))
        let fallback = StaticRenderer.plainText(expansion)
        precondition(fallback.utf8.count < 1024 * 1024 && fallback.contains("Showing up to 192 KiB"))
        let hostile = try read(Data("<script>alert('x')</script>\n![image](https://example.com/x.png)".utf8))
        let html = try render(hostile, "/tmp/<file>.md")
        precondition(!html.contains("<script>") && !html.contains("alert("))
        precondition(html.contains("default-src 'none'") && html.contains("prefers-color-scheme: dark"))
        precondition(!html.contains("<img") && html.contains("Image unavailable: image"))
        let largeHTML = StaticRenderer.preview(source: large, filePath: file.path, bundle: bundle)
        precondition(largeHTML.contains("Showing the first 4 MB") || largeHTML.contains("Showing up to 192 KiB"))
        precondition(!largeHTML.contains("data:font/woff2"))
        let invalidHTML = try render(invalid, file.path)
        precondition(invalidHTML.contains("Invalid UTF-8 bytes"))
        let repeated = try render(hostile, "/tmp/<file>.md")
        precondition(repeated == html)
        let rich = try read(Data("# Rich\n\n$x^2$\n\n~~~json\n{\"n\":1}\n~~~\n\n~~~mermaid\ngraph LR\nA-->B\n~~~".utf8))
        let richHTML = try render(rich, file.path)
        precondition(richHTML.contains("class=\"katex\"") && richHTML.contains("data:font/woff2"))
        precondition(richHTML.contains("--shiki-light:") && richHTML.contains("language-mermaid"))
        let mdx = try read(Data("# Inert\n\n<Widget onClick={() => run()} />".utf8))
        let mdxHTML = try render(mdx, file.path + "x")
        precondition(mdxHTML.contains("mdx-component"))
        let broken = directory.appendingPathComponent("Broken.bundle")
        let resources = broken.appendingPathComponent("Contents/Resources")
        try FileManager.default.createDirectory(at: resources, withIntermediateDirectories: true)
        try Data("<plist version=\"1.0\"><dict><key>CFBundleIdentifier</key><string>test.broken</string></dict></plist>".utf8)
            .write(to: broken.appendingPathComponent("Contents/Info.plist"))
        guard let brokenBundle = Bundle(path: broken.path) else { fatalError("Missing test bundle") }
        let script = resources.appendingPathComponent("render-core.js")
        try Data("globalThis.SimpleMDRenderCore={prepareStaticPreview(){return Promise.resolve({})},staticImageUrls(){return []},embedStaticImages(){return 'é'.repeat(4500000)}}".utf8).write(to: script)
        let oversized = StaticRenderer.preview(source: hostile, filePath: file.path, bundle: brokenBundle)
        precondition(oversized.contains("Preview unavailable") && oversized.utf8.count <= StaticRenderer.outputLimit)
        try Data("""
            globalThis.SimpleMDRenderCore={
                prepareStaticPreview(){return Promise.resolve({})},
                staticImageUrls(){throw Error('optional image stage started near the deadline')},
                embedStaticImages(){return 'Preview without images'}
            }
            """.utf8).write(to: script)
        let noImages = try StaticRenderer(bundle: brokenBundle, imageReserve: 2).html(source: hostile, filePath: file.path)
        precondition(noImages == "Preview without images")
        for code in ["throw Error('broken renderer')", "while(true) {}",
                     "globalThis.SimpleMDRenderCore={prepareStaticPreview(){return Promise.resolve().then(()=>{while(true){}})},staticImageUrls(){return []},embedStaticImages(){return ''}}"] {
            try Data(code.utf8).write(to: script)
            let start = ProcessInfo.processInfo.systemUptime
            let output = StaticRenderer.preview(source: hostile, filePath: file.path, bundle: brokenBundle, timeout: 0.05)
            precondition(ProcessInfo.processInfo.systemUptime - start < 1.5, "Watchdog failed")
            precondition(output.contains("Preview unavailable") && output.contains("&lt;script&gt;") && !output.contains("<script>"))
            let next = StaticRenderer.preview(source: rich, filePath: file.path, bundle: bundle)
            precondition(next.contains("class=\"katex\""), "Failed render blocked next preview")
        }
        print("PASS: watchdog cancels bundle and promise loops, JS exceptions show escaped source, next preview succeeds")
        print("PASS: real packaged JavaScriptCore renderer, math, Shiki, Mermaid code, inert MDX, hostile HTML, image placeholders, empty and invalid UTF-8, exact 4 MB and truncation, repeat render")
    }
}
