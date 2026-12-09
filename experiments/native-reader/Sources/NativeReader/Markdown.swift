import AppKit
import ImageIO
import UniformTypeIdentifiers
import cmark_gfm
import cmark_gfm_extensions

@MainActor
final class Markdown {
    static let headingID = NSAttributedString.Key("NativeReader.headingID")
    private static let extensions: [UnsafeMutablePointer<cmark_syntax_extension>] = {
        cmark_gfm_core_extensions_ensure_registered()
        let names = ["table", "strikethrough", "autolink", "tasklist"]
        return names.compactMap { name in name.withCString(cmark_find_syntax_extension) }
    }()

    static func render(_ bytes: Data, at url: URL) throws -> NSAttributedString {
        guard let parser = cmark_parser_new(CMARK_OPT_VALIDATE_UTF8) else {
            throw CocoaError(.fileReadUnknown)
        }
        defer { cmark_parser_free(parser) }
        for ext in extensions { cmark_parser_attach_syntax_extension(parser, ext) }
        if !bytes.isEmpty {
            bytes.withUnsafeBytes { buffer in
                cmark_parser_feed(parser, buffer.bindMemory(to: CChar.self).baseAddress, buffer.count)
            }
        }
        guard let root = cmark_parser_finish(parser) else { throw CocoaError(.fileReadCorruptFile) }
        defer { cmark_node_free(root) }
        let renderer = Markdown(folder: url.deletingLastPathComponent())
        renderer.output.beginEditing()
        renderer.blocks(root, indent: 0, depth: 0)
        renderer.output.endEditing()
        return renderer.output
    }

    private typealias Node = UnsafeMutablePointer<cmark_node>
    private typealias Attributes = [NSAttributedString.Key: Any]
    private let folder: URL
    private let output = NSMutableAttributedString()
    private let bodyFont = NSFont.systemFont(ofSize: 15)
    private let monoFont = NSFont.monospacedSystemFont(ofSize: 13, weight: .regular)
    private let codeBackground = NSColor.quaternaryLabelColor.withAlphaComponent(0.09)
    private var usedHeadings = Set<String>()
    private var imageCache: [String: NSImage] = [:]

    private init(folder: URL) {
        self.folder = folder.resolvingSymlinksInPath()
    }

    private func children(_ node: Node) -> AnySequence<Node> {
        AnySequence {
            var child = cmark_node_first_child(node)
            return AnyIterator {
                defer { child = child.flatMap(cmark_node_next) }
                return child
            }
        }
    }

    private func kind(_ node: Node) -> String {
        String(cString: cmark_node_get_type_string(node))
    }

    private func literal(_ node: Node) -> String {
        cmark_node_get_literal(node).map { String(cString: $0) } ?? ""
    }

    private func append(_ text: String, _ attributes: Attributes) {
        output.append(NSAttributedString(string: text, attributes: attributes))
    }

    private func paragraph(indent: CGFloat, spacing: CGFloat = 11) -> NSMutableParagraphStyle {
        let style = NSMutableParagraphStyle()
        style.firstLineHeadIndent = indent
        style.headIndent = indent
        style.paragraphSpacing = spacing
        style.lineBreakMode = .byWordWrapping
        return style
    }

    private func attributes(indent: CGFloat, spacing: CGFloat = 11) -> Attributes {
        [.font: bodyFont, .foregroundColor: NSColor.textColor,
         .paragraphStyle: paragraph(indent: indent, spacing: spacing)]
    }

    private func blocks(_ parent: Node, indent: CGFloat, depth: Int, prefix: String = "") {
        var prefix = prefix
        for node in children(parent) {
            block(node, indent: indent, depth: depth, prefix: prefix)
            prefix = ""
        }
        if !prefix.isEmpty { append(prefix + "\n", attributes(indent: indent, spacing: 3)) }
    }

    private func block(_ node: Node, indent: CGFloat, depth: Int, prefix: String) {
        var style = attributes(indent: indent, spacing: prefix.isEmpty ? 11 : 3)
        guard depth < 100 else {
            append("[Nested content omitted]\n", style)
            return
        }
        switch kind(node) {
        case "heading":
            let level = max(1, min(6, Int(cmark_node_get_heading_level(node))))
            style[.font] = NSFont.systemFont(ofSize: [30, 24, 21, 18, 16, 15][level - 1], weight: .bold)
            let layout = paragraph(indent: indent)
            layout.paragraphSpacingBefore = 7
            style[.paragraphStyle] = layout
            let start = output.length
            inlineChildren(node, style, depth: 0)
            let range = NSRange(location: start, length: output.length - start)
            if range.length > 0 {
                let title = output.mutableString.substring(with: range)
                let base = title.lowercased().filter { $0.isLetter || $0.isNumber || " _-".contains($0) }
                    .replacingOccurrences(of: " ", with: "-")
                var id = base
                var suffix = 1
                while !usedHeadings.insert(id).inserted {
                    id = "\(base)-\(suffix)"
                    suffix += 1
                }
                output.addAttribute(Self.headingID, value: id, range: range)
            }
            append("\n", style)
        case "paragraph":
            if !prefix.isEmpty {
                let layout = paragraph(indent: indent, spacing: 3)
                layout.headIndent += 20
                style[.paragraphStyle] = layout
                append(prefix, style)
            }
            inlineChildren(node, style, depth: 0)
            append("\n", style)
        case "block_quote":
            if !prefix.isEmpty { append(prefix + "\n", style) }
            blocks(node, indent: indent + 20, depth: depth + 1)
        case "list":
            if !prefix.isEmpty { append(prefix + "\n", style) }
            let ordered = cmark_node_get_list_type(node) == CMARK_ORDERED_LIST
            let start = Int(cmark_node_get_list_start(node))
            for (index, item) in children(node).enumerated() {
                let marker: String
                if kind(item) == "tasklist" {
                    marker = cmark_gfm_extensions_get_tasklist_item_checked(item) ? "☑ " : "☐ "
                } else {
                    marker = ordered ? "\(start + index). " : "• "
                }
                blocks(item, indent: indent + 18, depth: depth + 1, prefix: marker)
            }
        case "code_block", "html_block":
            if !prefix.isEmpty { append(prefix + "\n", style) }
            style[.font] = monoFont
            style[.backgroundColor] = codeBackground
            let text = literal(node)
            append(text.hasSuffix("\n") ? text : text + "\n", style)
        case "thematic_break":
            append("⁂\n", style)
        case "table":
            if !prefix.isEmpty { append(prefix + "\n", style) }
            table(node, indent: indent)
        default:
            blocks(node, indent: indent, depth: depth + 1, prefix: prefix)
        }
    }

    private func table(_ node: Node, indent: CGFloat) {
        let table = NSTextTable()
        table.numberOfColumns = Int(cmark_gfm_extensions_get_table_columns(node))
        table.layoutAlgorithm = .fixedLayoutAlgorithm
        table.collapsesBorders = true
        let alignments = cmark_gfm_extensions_get_table_alignments(node)
        for (rowIndex, row) in children(node).enumerated() {
            let header = cmark_gfm_extensions_get_table_row_is_header(row) != 0
            for (column, cell) in children(row).enumerated() {
                let block = NSTextTableBlock(table: table, startingRow: rowIndex, rowSpan: 1,
                                             startingColumn: column, columnSpan: 1)
                block.setWidth(5, type: .absoluteValueType, for: .padding)
                block.setWidth(0.5, type: .absoluteValueType, for: .border)
                block.setBorderColor(.separatorColor)
                if header { block.backgroundColor = .controlBackgroundColor }
                let layout = paragraph(indent: indent, spacing: 0)
                layout.textBlocks = [block]
                switch alignments?[column] {
                case 99: layout.alignment = .center
                case 114: layout.alignment = .right
                default: break
                }
                var style = attributes(indent: indent)
                style[.paragraphStyle] = layout
                if header { style[.font] = NSFont.boldSystemFont(ofSize: bodyFont.pointSize) }
                inlineChildren(cell, style, depth: 0)
                append("\n", style)
            }
        }
    }

    private func inlineChildren(_ parent: Node, _ style: Attributes, depth: Int) {
        guard depth < 100 else {
            append("[Nested content omitted]", style)
            return
        }
        for node in children(parent) {
            var styled = style
            let font = (style[.font] as? NSFont) ?? bodyFont
            switch kind(node) {
            case "text", "html_inline":
                append(literal(node), style)
            case "softbreak":
                append(" ", style)
            case "linebreak":
                append("\u{2028}", style)
            case "code":
                styled[.font] = monoFont
                styled[.backgroundColor] = codeBackground
                append(literal(node), styled)
            case "strong", "emph":
                let trait: NSFontTraitMask = kind(node) == "strong" ? .boldFontMask : .italicFontMask
                styled[.font] = NSFontManager.shared.convert(font, toHaveTrait: trait)
                inlineChildren(node, styled, depth: depth + 1)
            case "strikethrough":
                styled[.strikethroughStyle] = NSUnderlineStyle.single.rawValue
                inlineChildren(node, styled, depth: depth + 1)
            case "link":
                if let link = destination(node), Self.allowedLink(link) {
                    styled[.link] = link
                    styled[.foregroundColor] = NSColor.linkColor
                    styled[.underlineStyle] = NSUnderlineStyle.single.rawValue
                }
                inlineChildren(node, styled, depth: depth + 1)
            case "image":
                if let image = destination(node).flatMap(rasterImage) {
                    let attachment = NSTextAttachment()
                    attachment.image = image
                    let run = NSMutableAttributedString(attachment: attachment)
                    run.addAttributes(style, range: NSRange(location: 0, length: run.length))
                    output.append(run)
                } else {
                    append("[", style)
                    inlineChildren(node, style, depth: depth + 1)
                    append("]", style)
                }
            default:
                inlineChildren(node, style, depth: depth + 1)
            }
        }
    }

    private func destination(_ node: Node) -> URL? {
        cmark_node_get_url(node).flatMap { URL(string: String(cString: $0)) }
    }

    static func allowedLink(_ url: URL) -> Bool {
        if url.absoluteString.hasPrefix("#") { return true }
        return ["https", "http"].contains(url.scheme?.lowercased() ?? "") && url.host?.isEmpty == false
    }

    private func rasterImage(_ url: URL) -> NSImage? {
        guard url.scheme == nil, url.host == nil, !url.path.hasPrefix("/"), !url.path.isEmpty else { return nil }
        if let cached = imageCache[url.path] { return cached }
        guard imageCache.count < 32 else { return nil }
        let file = folder.appendingPathComponent(url.path).resolvingSymlinksInPath()
        guard file.path.hasPrefix(folder.path == "/" ? "/" : folder.path + "/"),
              let (data, _) = try? readRegularFile(file, limit: 8_000_000),
              let source = CGImageSourceCreateWithData(data as CFData, nil),
              let identifier = CGImageSourceGetType(source) as String?,
              let type = UTType(identifier), [.png, .jpeg, .gif, .webP, .tiff, .heic].contains(type),
              let bitmap = CGImageSourceCreateThumbnailAtIndex(source, 0, [
                kCGImageSourceCreateThumbnailFromImageAlways: true,
                kCGImageSourceCreateThumbnailWithTransform: true,
                kCGImageSourceThumbnailMaxPixelSize: 560,
              ] as CFDictionary) else { return nil }
        let image = NSImage(cgImage: bitmap, size: NSSize(width: bitmap.width, height: bitmap.height))
        imageCache[url.path] = image
        return image
    }
}
