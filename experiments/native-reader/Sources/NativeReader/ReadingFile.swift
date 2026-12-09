import Darwin
import Foundation

struct FileStamp: Equatable {
    let device: dev_t
    let inode: ino_t
    let size: off_t
    let modified: timespec
    let changed: timespec

    init(_ info: stat) {
        device = info.st_dev
        inode = info.st_ino
        size = info.st_size
        modified = info.st_mtimespec
        changed = info.st_ctimespec
    }

    static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.device == rhs.device && lhs.inode == rhs.inode && lhs.size == rhs.size &&
        lhs.modified.tv_sec == rhs.modified.tv_sec && lhs.modified.tv_nsec == rhs.modified.tv_nsec &&
        lhs.changed.tv_sec == rhs.changed.tv_sec && lhs.changed.tv_nsec == rhs.changed.tv_nsec
    }
}

private func checkRegularFile(_ info: stat, limit: Int) throws {
    guard info.st_mode & S_IFMT == S_IFREG else { throw CocoaError(.fileReadUnsupportedScheme) }
    guard info.st_size <= limit else { throw CocoaError(.fileReadTooLarge) }
}

func readRegularFile(_ url: URL, limit: Int) throws -> (Data, FileStamp) {
    let descriptor = try url.withUnsafeFileSystemRepresentation { path in
        guard let path else { throw CocoaError(.fileReadInvalidFileName) }
        let descriptor = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC)
        guard descriptor >= 0 else { throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO) }
        return descriptor
    }
    let file = FileHandle(fileDescriptor: descriptor, closeOnDealloc: true)
    defer { try? file.close() }
    var info = stat()
    guard fstat(descriptor, &info) == 0 else { throw CocoaError(.fileReadUnknown) }
    try checkRegularFile(info, limit: limit)
    let stamp = FileStamp(info)
    let data = try file.read(upToCount: limit + 1) ?? Data()
    guard data.count <= limit else { throw CocoaError(.fileReadTooLarge) }
    guard fstat(descriptor, &info) == 0, FileStamp(info) == stamp, data.count == stamp.size else {
        throw CocoaError(.fileReadUnknown)
    }
    return (data, stamp)
}

@MainActor
final class ReadingFile {
    static let byteLimit = 32_000_000

    let url: URL
    private var stamp: FileStamp?

    init(url: URL) { self.url = url }

    func refresh() throws -> NSAttributedString? {
        var info = stat()
        guard url.withUnsafeFileSystemRepresentation({ stat($0, &info) }) == 0 else {
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
        if stamp == FileStamp(info) { return nil }
        let (bytes, readStamp) = try readRegularFile(url, limit: Self.byteLimit)
        let text = try Markdown.render(bytes, at: url)
        stamp = readStamp
        return text
    }
}
