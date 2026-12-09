import AppKit
import Testing
@testable import NativeReader

@MainActor
@Test func rendersGFMAsNativeText() throws {
    let markdown = """
    # Heading

    > Quoted **bold**

    3. Ordered
    4. Next

    - [x] Done
    - [ ] Pending

    | Left | Right |
    | :--- | ---: |
    | one | two |

    [Web](https://example.test) and [Unsafe](file:///Applications/Safari.app)
    <script>never()</script>

    ```js
    never()
    ```
    """
    let doc = try Markdown.render(Data(markdown.utf8), at: URL(fileURLWithPath: "/tmp/example.md"))
    let text = doc.string as NSString
    func attributes(_ needle: String) throws -> [NSAttributedString.Key: Any] {
        let range = text.range(of: needle)
        try #require(range.location != NSNotFound, "Missing \(needle)")
        return doc.attributes(at: range.location, effectiveRange: nil)
    }
    let heading = try #require(try attributes("Heading")[.font] as? NSFont)
    let body = try #require(try attributes("Quoted")[.font] as? NSFont)
    #expect(heading.pointSize > body.pointSize)
    #expect(try (attributes("Quoted")[.paragraphStyle] as? NSParagraphStyle)?.headIndent ?? 0 > 0)
    #expect(text.contains("3. Ordered\n4. Next"))
    #expect(text.contains("☑ Done\n☐ Pending"))
    let cell = try #require((try attributes("two")[.paragraphStyle] as? NSParagraphStyle)?.textBlocks.first as? NSTextTableBlock)
    #expect(cell.startingColumn == 1)
    #expect(try (attributes("two")[.paragraphStyle] as? NSParagraphStyle)?.alignment == .right)
    #expect(try (attributes("Web")[.link] as? URL)?.absoluteString == "https://example.test")
    #expect(try attributes("Unsafe")[.link] == nil)
    #expect(text.contains("<script>never()</script>"))
    #expect(try attributes("never()\n")[.backgroundColor] != nil)
}

@MainActor
@Test func attachesRasterImagesAndUsesAltTextForUnloadedImages() throws {
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
    defer { try? FileManager.default.removeItem(at: folder) }
    let png = try #require(Data(base64Encoded: "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aZYoAAAAASUVORK5CYII="))
    try png.write(to: folder.appendingPathComponent("pixel.png"))
    let source = "![Local](pixel.png) ![Remote](https://example.test/pixel.png) ![Missing](missing.png)"
    let text = try Markdown.render(Data(source.utf8), at: folder.appendingPathComponent("example.md"))
    let attachment = text.attribute(.attachment, at: 0, effectiveRange: nil) as? NSTextAttachment
    #expect(attachment?.image?.size == NSSize(width: 1, height: 1))
    #expect(text.string.contains("[Remote] [Missing]"))
}

@MainActor
@Test func followsWritesAndReplacementWithoutLosingLastDocument() throws {
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
    defer { try? FileManager.default.removeItem(at: folder) }
    let url = folder.appendingPathComponent("example.md")
    try Data("First".utf8).write(to: url)
    let document = ReadingFile(url: url)
    #expect(try document.refresh()?.string == "First\n")
    #expect(try document.refresh() == nil)
    try Data("Second".utf8).write(to: url)
    #expect(try document.refresh()?.string == "Second\n")
    try Data("Change".utf8).write(to: url, options: .atomic)
    #expect(try document.refresh()?.string == "Change\n")
    try FileManager.default.removeItem(at: url)
    #expect(throws: (any Error).self) { try document.refresh() }
    try Data("Back".utf8).write(to: url)
    #expect(try document.refresh()?.string == "Back\n")
    #expect(try Data(contentsOf: url) == Data("Back".utf8))
}
