import Foundation

func readRegularFile(_ url: URL, limit: Int) throws -> Data {
    guard url.isFileURL else { throw CocoaError(.fileReadUnsupportedScheme) }
    let descriptor = url.withUnsafeFileSystemRepresentation { pointer in
        pointer.map { open($0, O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW_ANY | O_NOCTTY) } ?? -1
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
