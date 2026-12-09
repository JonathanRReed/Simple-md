import AppKit
import Darwin
import ImageIO
import UniformTypeIdentifiers

@main
enum Entry {
    @MainActor
    static func main() {
        let args = Array(CommandLine.arguments.dropFirst())
        if args.first == "--help" {
            print("NativeReader [file] | --headless file [--full] [--bitmap output.png]")
            return
        }
        if args.first == "--headless" {
            do {
                try headless(Array(args.dropFirst()))
            } catch {
                FileHandle.standardError.write(Data("\(error.localizedDescription)\n".utf8))
                exit(1)
            }
            return
        }

        let app = NSApplication.shared
        let delegate = ReaderWindow(url: args.first.map { URL(fileURLWithPath: $0) })
        app.delegate = delegate
        app.setActivationPolicy(.regular)
        app.run()
        withExtendedLifetime(delegate) {}
    }

    @MainActor
    private static func headless(_ args: [String]) throws {
        guard let file = args.first else { throw CocoaError(.fileReadInvalidFileName) }
        let start = DispatchTime.now()
        let url = URL(fileURLWithPath: file)
        let (bytes, _) = try readRegularFile(url, limit: ReadingFile.byteLimit)
        let read = DispatchTime.now()
        let text = try Markdown.render(bytes, at: url)
        let rendered = DispatchTime.now()
        let layout = TextLayout(text, width: TextLayout.viewport.width - 2 * TextLayout.inset.width)
        let bitmap = try layout.drawFirstScreen()
        let first = DispatchTime.now()
        FileHandle.standardOutput.write(Data("first-screen\n".utf8))
        let firstMemory = physicalMemory()

        if let index = args.firstIndex(of: "--bitmap"), args.indices.contains(index + 1) {
            let output = URL(fileURLWithPath: args[index + 1])
            guard let image = bitmap.makeImage(),
                  let destination = CGImageDestinationCreateWithURL(output as CFURL, UTType.png.identifier as CFString, 1, nil) else {
                throw CocoaError(.fileWriteUnknown)
            }
            CGImageDestinationAddImage(destination, image, nil)
            guard CGImageDestinationFinalize(destination) else { throw CocoaError(.fileWriteUnknown) }
        }
        let ink = bitmap.data?.assumingMemoryBound(to: UInt32.self)
        let inkPixels = (0..<bitmap.height).reduce(0) { total, row in
            total + (0..<bitmap.width).count { column in
                ink?[row * (bitmap.bytesPerRow / 4) + column] != UInt32.max
            }
        }
        var result: [String: Any] = [
            "bytes": bytes.count,
            "utf16Units": text.length,
            "inkPixels": inkPixels,
            "readMs": milliseconds(start, read),
            "parseAndStyleMs": milliseconds(read, rendered),
            "bitmapMs": milliseconds(rendered, first),
            "firstScreenFootprintBytes": firstMemory.physical,
            "firstScreenPeakFootprintBytes": firstMemory.peak,
        ]
        if args.contains("--full") {
            let start = DispatchTime.now()
            layout.manager.allowsNonContiguousLayout = false
            layout.manager.ensureLayout(for: layout.container)
            result["fullLayoutExtraMs"] = milliseconds(start, DispatchTime.now())
            result["fullLayoutHeight"] = layout.manager.usedRect(for: layout.container).height
            let memory = physicalMemory()
            result["fullLayoutFootprintBytes"] = memory.physical
            result["fullLayoutPeakFootprintBytes"] = memory.peak
        }
        let data = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
        FileHandle.standardOutput.write(data + Data([10]))
    }

    private static func milliseconds(_ start: DispatchTime, _ end: DispatchTime) -> Double {
        Double(end.uptimeNanoseconds - start.uptimeNanoseconds) / 1_000_000
    }

    private static func physicalMemory() -> (physical: UInt64, peak: UInt64) {
        var usage = rusage_info_v4()
        let status = withUnsafeMutableBytes(of: &usage) {
            proc_pid_rusage(getpid(), RUSAGE_INFO_V4, $0.baseAddress!.assumingMemoryBound(to: rusage_info_t?.self))
        }
        precondition(status == 0, "Could not read physical footprint")
        return (usage.ri_phys_footprint, usage.ri_lifetime_max_phys_footprint)
    }
}
