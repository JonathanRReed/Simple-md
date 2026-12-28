import Foundation

struct PreviewSource {
    static let byteLimit = 4 * 1024 * 1024
    let text: String
    let truncated: Bool
    let invalidUtf8: Bool

    static func read(_ url: URL) throws -> PreviewSource {
        let data = try readRegularFile(url, limit: byteLimit + 1)
        guard !data.contains(0) else { throw CocoaError(.fileReadCorruptFile) }
        let truncated = data.count > byteLimit
        let size = min(data.count, byteLimit)
        let end = truncated ? utf8PrefixEnd(data, at: size) : size
        let prefix = data.prefix(end)
        return PreviewSource(text: String(decoding: prefix, as: UTF8.self),
                             truncated: truncated, invalidUtf8: String(data: prefix, encoding: .utf8) == nil)
    }

    // Only omit a closed metadata block and leading module declarations.
    // Keep the original text intact for literal fallback.
    func body(mdx: Bool) -> String {
        var rest = text[...]
        func takeLine() -> Substring {
            let line = rest.prefix { !$0.isNewline }
            rest = rest[line.endIndex...].dropFirst()
            return line
        }
        if rest.first == "\u{feff}" { rest = rest.dropFirst() }
        if rest.hasPrefix("---") {
            let start = rest
            var closed = false
            if takeLine().trimmingCharacters(in: .whitespaces) == "---" {
                while !rest.isEmpty {
                    let line = takeLine().trimmingCharacters(in: .whitespaces)
                    if line == "---" || line == "..." { closed = true; break }
                }
            }
            if !closed { rest = start }
        }
        if mdx {
            while !rest.isEmpty {
                let start = rest
                let line = takeLine().trimmingCharacters(in: .whitespaces)
                if !line.isEmpty && !line.hasPrefix("import ") && !line.hasPrefix("export ") {
                    rest = start
                    break
                }
            }
        }
        return String(rest)
    }

    // The lookahead byte distinguishes a clipped scalar from a malformed suffix.
    private static func utf8PrefixEnd(_ data: Data, at size: Int) -> Int {
        var lead = size - 1
        while lead > max(0, size - 3), data[lead] & 0xc0 == 0x80 { lead -= 1 }
        let byte = data[lead]
        let length = byte >= 0xc2 && byte <= 0xdf ? 2 : byte >= 0xe0 && byte <= 0xef ? 3 : byte >= 0xf0 && byte <= 0xf4 ? 4 : 1
        guard size - lead < length else { return size }
        for index in (lead + 1)...size {
            let continuation = data[index]
            guard (0x80...0xbf).contains(continuation) else { return size }
            if index == lead + 1 {
                if byte == 0xe0 && continuation < 0xa0 || byte == 0xed && continuation > 0x9f ||
                    byte == 0xf0 && continuation < 0x90 || byte == 0xf4 && continuation > 0x8f { return size }
            }
        }
        return lead
    }
}
