import AppKit
import ImageIO
import UniformTypeIdentifiers

struct Pictures {
    let folder: URL
    let dark: Bool
    let deadline: DispatchTime
    private(set) var bytes = 4 * 1024 * 1024
    private(set) var pixels = 16_777_216

    func hidden(_ url: URL) -> Bool {
        url.fragment == (dark ? "gh-light-mode-only" : "gh-dark-mode-only")
    }

    mutating func image(_ url: URL, now: DispatchTime = .now()) -> CGImage? {
        guard now + .milliseconds(100) < deadline, bytes > 0, pixels > 0,
              url.scheme == nil, url.host == nil, !url.path.hasPrefix("/"),
              !url.pathComponents.contains(".."), !url.path.contains("\0"),
              !hidden(url)
        else { return nil }

        let limit = min(bytes, 2 * 1024 * 1024)
        let file = folder.appendingPathComponent(url.path)
        guard let data = try? readRegularFile(file, limit: limit + 1), data.count <= limit,
              let source = CGImageSourceCreateWithData(data as CFData, nil),
              let kind = CGImageSourceGetType(source) as String?,
              [UTType.png, .jpeg, .gif, .webP].contains(where: { $0.identifier == kind }),
              let info = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
              let width = info[kCGImagePropertyPixelWidth] as? Int,
              let height = info[kCGImagePropertyPixelHeight] as? Int,
              width > 0, height > 0, width <= pixels / height else { return nil }
        let options: [CFString: Any] = [kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true, kCGImageSourceThumbnailMaxPixelSize: 1200]
        guard let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary) else { return nil }
        bytes -= data.count
        pixels -= width * height
        return image
    }
}
