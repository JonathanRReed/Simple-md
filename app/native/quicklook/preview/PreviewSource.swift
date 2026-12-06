import Foundation

struct PreviewSource {
    static let byteLimit = 4 * 1024 * 1024
    let text: String
    let bytesRead: Int
    let truncated: Bool
    let invalidUtf8: Bool

    static func read(_ url: URL) throws -> PreviewSource {
        let data = try readRegularFile(url, limit: byteLimit + 1)
        let truncated = data.count > byteLimit
        let size = min(data.count, byteLimit)
        let end = truncated ? utf8PrefixEnd(data, at: size) : size
        let prefix = data.prefix(end)
        return PreviewSource(text: String(decoding: prefix, as: UTF8.self), bytesRead: size,
                             truncated: truncated, invalidUtf8: String(data: prefix, encoding: .utf8) == nil)
    }

    static func readRegularFile(_ url: URL, limit: Int) throws -> Data {
        let descriptor = url.withUnsafeFileSystemRepresentation { pointer in
            pointer.map { open($0, O_RDONLY | O_NONBLOCK | O_CLOEXEC) } ?? -1
        }
        guard descriptor >= 0 else { throw CocoaError(.fileReadNoPermission) }
        let file = FileHandle(fileDescriptor: descriptor, closeOnDealloc: true)
        defer { try? file.close() }
        var info = stat()
        guard fstat(descriptor, &info) == 0, info.st_mode & S_IFMT == S_IFREG else {
            throw CocoaError(.fileReadUnsupportedScheme)
        }
        var result = Data()
        while result.count < limit, let chunk = try file.read(upToCount: limit - result.count), !chunk.isEmpty {
            result.append(chunk)
        }
        return result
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
