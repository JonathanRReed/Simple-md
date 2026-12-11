import Foundation
import JavaScriptCore
import ImageIO
import os

// JavaScriptCore exports its execution watchdog through these C entry points.
@_silgen_name("JSContextGroupSetExecutionTimeLimit")
private func setExecutionLimit(_ group: JSContextGroupRef!, _ seconds: Double,
    _ callback: (@convention(c) (JSContextRef?, UnsafeMutableRawPointer?) -> Bool)?, _ data: UnsafeMutableRawPointer?)
@_silgen_name("JSContextGroupClearExecutionTimeLimit")
private func clearExecutionLimit(_ group: JSContextGroupRef!)

// Each request owns its context. JavaScript has no host APIs or file callbacks.
final class StaticRenderer {
    static let outputLimit = 8 * 1024 * 1024
    static let imagePixelLimit = 16_777_216
    private let imageReserve: TimeInterval
    private let deadline: TimeInterval
    private let context: JSContext
    private let render: JSValue
    private let imageUrls: JSValue
    private let embedImages: JSValue
    private let logger = Logger(subsystem: "com.jonathanreed.simplemd.quicklook", category: "renderer")

    init(bundle: Bundle, timeout: TimeInterval = 1.5, imageReserve: TimeInterval = 0.1) throws {
        self.imageReserve = imageReserve
        let started = ProcessInfo.processInfo.systemUptime
        deadline = started + timeout
        guard let context = JSContext(),
              let url = bundle.url(forResource: "render-core", withExtension: "js") else {
            throw CocoaError(.fileNoSuchFile)
        }
        self.context = context
        setExecutionLimit(JSContextGetGroup(context.jsGlobalContextRef), max(0.001, deadline - ProcessInfo.processInfo.systemUptime), { _, _ in true }, nil)
        let created = ProcessInfo.processInfo.systemUptime
        let code = try String(contentsOf: url, encoding: .utf8)
        let read = ProcessInfo.processInfo.systemUptime
        context.evaluateScript(code, withSourceURL: url)
        let evaluated = ProcessInfo.processInfo.systemUptime
        if let error = context.exception { throw Self.failure(error.toString()) }
        // JSC drains ECMAScript promise jobs when this outer call returns. The bundle
        // performs no asynchronous host I/O. A missing result fails the request.
        guard let render = context.evaluateScript("""
            (function(source, filePath, options) {
                const result = {};
                SimpleMDRenderCore.prepareStaticPreview(source, filePath, options).then(
                    tree => result.tree = tree, error => result.error = String(error));
                return result;
            })
            """),
              let imageUrls = context.evaluateScript("(document => SimpleMDRenderCore.staticImageUrls(document).slice(0, 32))"),
              let embedImages = context.evaluateScript("""
                  (function(tree, resources, limit) {
                      const output = SimpleMDRenderCore.embedStaticImages(tree, resources, limit);
                      return typeof output === 'string' && output.length <= limit ? output : null;
                  })
                  """),
              !imageUrls.isUndefined, !embedImages.isUndefined else { throw Self.failure("Missing browser renderer") }
        self.render = render
        self.imageUrls = imageUrls
        self.embedImages = embedImages
        logger.notice("Renderer initialized context_ms=\((created-started)*1000) bundle_read_ms=\((read-created)*1000) bundle_eval_ms=\((evaluated-read)*1000) bundle_bytes=\(code.utf8.count)")
    }

    deinit { clearExecutionLimit(JSContextGetGroup(context.jsGlobalContextRef)) }

    private func armDeadline() throws {
        let remaining = deadline - ProcessInfo.processInfo.systemUptime
        guard remaining > 0 else { throw Self.failure("Preview deadline exceeded") }
        setExecutionLimit(JSContextGetGroup(context.jsGlobalContextRef), remaining, { _, _ in true }, nil)
    }

    static func plainText(_ source: PreviewSource) -> String {
        let fallbackLimit = 192 * 1024
        let clipped = source.text.utf8.count > fallbackLimit
        var end = source.text.utf8.index(source.text.utf8.startIndex, offsetBy: min(source.text.utf8.count, fallbackLimit))
        while end < source.text.utf8.endIndex && source.text.utf8[end] & 0xc0 == 0x80 {
            source.text.utf8.formIndex(before: &end)
        }
        let escaped = String(decoding: source.text.utf8[..<end], as: UTF8.self)
            .replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;").replacingOccurrences(of: ">", with: "&gt;")
        let notice = (clipped ? " Showing up to 192 KiB of source." : source.truncated ? " Showing the first 4 MB." : "") +
            (source.invalidUtf8 ? " Invalid UTF-8 bytes appear as replacement characters." : "")
        return "<!doctype html><meta charset=\"utf-8\"><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\"><style>:root{color-scheme:light dark}body{margin:0;padding:20px 24px;background:#f9f6f0;color:#1d1b18;font:14px/1.6 system-ui,-apple-system,sans-serif}p{margin:0 0 12px;color:#57524a}pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.55 ui-monospace,SFMono-Regular,Menlo,monospace}@media(prefers-color-scheme:dark){body{background:#181614;color:#ede7dc}p{color:#b5ac9c}}</style><p>Preview unavailable. Showing source.\(notice)</p><pre>\(escaped)</pre>"
    }

    static func preview(source: PreviewSource, filePath: String, bundle: Bundle, timeout: TimeInterval = 1.5) -> String {
        do { return try StaticRenderer(bundle: bundle, timeout: timeout).html(source: source, filePath: filePath) }
        catch { return plainText(source) }
    }

    func html(source: PreviewSource, filePath: String) throws -> String {
        try armDeadline()
        context.exception = nil
        let started = ProcessInfo.processInfo.systemUptime
        let options = ["truncated": source.truncated, "invalidUtf8": source.invalidUtf8]
        let result = render.call(withArguments: [source.text, filePath, options])
        func resultError() -> String? {
            let error = result?.forProperty("error")
            return error?.isString == true ? error?.toString() : nil
        }
        guard context.exception == nil, let document = result?.forProperty("tree"), document.isObject else {
            throw Self.failure(context.exception?.toString() ?? resultError() ?? "Static renderer promise did not produce HTML")
        }
        let rendered = ProcessInfo.processInfo.systemUptime
        var urls: [String] = []
        var resources: [String: String] = [:]
        var remainingBytes = 4 * 1024 * 1024
        var remainingPixels = Self.imagePixelLimit
        if deadline - rendered > imageReserve {
            try armDeadline()
            urls = imageUrls.call(withArguments: [document])?.toArray() as? [String] ?? []
        }
        // Optional image reads leave time for serialization. Never request a sandbox grant.
        for address in urls {
            guard deadline - ProcessInfo.processInfo.systemUptime > imageReserve,
                  remainingBytes > 0, remainingPixels > 0 else { break }
            guard let url = URL(string: address), url.isFileURL, url.host == nil || url.host == "" || url.host == "localhost" else { continue }
            let limit = min(2 * 1024 * 1024, remainingBytes)
            guard let data = try? readRegularFile(url, limit: limit + 1), data.count <= limit,
                  let image = CGImageSourceCreateWithData(data as CFData, nil),
                  let type = CGImageSourceGetType(image) as String?,
                  let mime = ["public.png": "image/png", "public.jpeg": "image/jpeg", "com.compuserve.gif": "image/gif", "org.webmproject.webp": "image/webp"][type],
                  let pixels = Self.decodedPixels(image, limit: remainingPixels) else { continue }
            remainingBytes -= data.count
            remainingPixels -= pixels
            resources[address] = "data:\(mime);base64,\(data.base64EncodedString())"
        }
        try armDeadline()
        guard let embedded = embedImages.call(withArguments: [document, resources, Self.outputLimit]), context.exception == nil,
              embedded.isString, let output = embedded.toString(),
              output.utf8.count <= Self.outputLimit else { throw Self.failure("Invalid or oversized preview output") }
        let completed = ProcessInfo.processInfo.systemUptime
        logger.notice("Renderer rendered render_ms=\((rendered-started)*1000) images_ms=\((completed-rendered)*1000) images_requested=\(urls.count) images_embedded=\(resources.count)")
        return output
    }

    private static func decodedPixels(_ image: CGImageSource, limit: Int) -> Int? {
        let frames = CGImageSourceGetCount(image)
        guard frames > 0, frames <= 128 else { return nil }
        var canvas = 0
        for index in 0..<frames {
            guard let properties = CGImageSourceCopyPropertiesAtIndex(image, index, nil) as? [CFString: Any],
                  let width = properties[kCGImagePropertyPixelWidth] as? Int,
                  let height = properties[kCGImagePropertyPixelHeight] as? Int,
                  width > 0, height > 0, width <= 8192, height <= 8192 else { return nil }
            canvas = max(canvas, width * height)
            if canvas > limit / frames { return nil }
        }
        return canvas * frames
    }

    private static func failure(_ message: String?) -> NSError {
        NSError(domain: "SimpleMDStaticRenderer", code: 1,
                userInfo: [NSLocalizedDescriptionKey: message ?? "Invalid renderer output"])
    }
}
