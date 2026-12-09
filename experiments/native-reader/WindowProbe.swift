import CoreGraphics
import Darwin
import Foundation
import ScreenCaptureKit
import Vision

// The capture queue reads screen frames while the main actor launches the app.
// The lock protects the launch identity and the first matching timestamp.
private final class VisibleText: NSObject, SCStreamOutput, @unchecked Sendable {
    private let lock = NSLock()
    private let displayBounds: CGRect
    private let expected: String
    private var launch: (pid: pid_t, ticks: UInt64)?
    private var match: UInt64?

    init(displayBounds: CGRect, expected: String) {
        self.displayBounds = displayBounds
        self.expected = expected.lowercased()
    }

    func started(pid: pid_t, ticks: UInt64) {
        lock.withLock { launch = (pid, ticks) }
    }

    var foundAt: UInt64? { lock.withLock { match } }

    func stream(_ stream: SCStream, didOutputSampleBuffer sample: CMSampleBuffer, of type: SCStreamOutputType) {
        guard type == .screen, foundAt == nil, let launch = lock.withLock({ launch }),
              let frame = (CMSampleBufferGetSampleAttachmentsArray(sample, createIfNecessary: false)
                           as? [[SCStreamFrameInfo: Any]])?.first,
              frame[.status] as? Int == SCFrameStatus.complete.rawValue,
              let ticks = frame[.displayTime] as? UInt64, ticks >= launch.ticks,
              let pixels = sample.imageBuffer, let area = windowArea(pid: launch.pid) else { return }

        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .fast
        request.usesLanguageCorrection = false
        request.regionOfInterest = area
        let handler = VNImageRequestHandler(cvPixelBuffer: pixels)
        guard (try? handler.perform([request])) != nil else { return }
        let lines = request.results?.compactMap { $0.topCandidates(1).first?.string.lowercased() } ?? []
        if lines.joined(separator: " ").contains(expected) {
            lock.withLock { match = ticks }
        }
    }

    private func windowArea(pid: pid_t) -> CGRect? {
        guard let windows = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]],
              let window = windows.first(where: {
                  $0[kCGWindowOwnerPID as String] as? pid_t == pid && $0[kCGWindowLayer as String] as? Int == 0
              }),
              let bounds = window[kCGWindowBounds as String] as? [String: CGFloat],
              let x = bounds["X"], let y = bounds["Y"], let width = bounds["Width"], let height = bounds["Height"]
        else { return nil }

        let body = CGRect(x: x, y: y + 44, width: width, height: max(0, height - 44)).intersection(displayBounds)
        guard !body.isEmpty else { return nil }
        return CGRect(x: (body.minX - displayBounds.minX) / displayBounds.width,
                      y: (displayBounds.maxY - body.maxY) / displayBounds.height,
                      width: body.width / displayBounds.width, height: body.height / displayBounds.height)
    }
}

private struct ProbeFailure: LocalizedError {
    let errorDescription: String?
    init(_ message: String) { errorDescription = message }
}

@main
enum WindowProbe {
    static func main() async {
        do {
            try await measure()
        } catch {
            FileHandle.standardError.write(Data("\(error.localizedDescription)\n".utf8))
            exit(1)
        }
    }

    private static func measure() async throws {
        let args = Array(CommandLine.arguments.dropFirst())
        guard args.count >= 4 else { throw ProbeFailure("Expected OCR text, memory mode, executable, and arguments.") }
        guard CGPreflightScreenCaptureAccess() else {
            throw ProbeFailure("Allow Screen Recording for the terminal that runs this command, then retry.")
        }
        let screens = try await SCShareableContent.excludingDesktopWindows(true, onScreenWindowsOnly: true)
        let id = CGMainDisplayID()
        guard let display = screens.displays.first(where: { $0.displayID == id }) else {
            throw ProbeFailure("The main display is unavailable.")
        }

        let detector = VisibleText(displayBounds: CGDisplayBounds(id), expected: args[0])
        let settings = SCStreamConfiguration()
        settings.width = CGDisplayPixelsWide(id)
        settings.height = CGDisplayPixelsHigh(id)
        settings.minimumFrameInterval = CMTime(value: 1, timescale: 60)
        settings.showsCursor = false
        let stream = SCStream(filter: SCContentFilter(display: display, excludingWindows: []),
                              configuration: settings, delegate: nil)
        try stream.addStreamOutput(detector, type: .screen, sampleHandlerQueue: DispatchQueue(label: "native-reader-ocr"))
        try await stream.startCapture()

        let child = Process()
        child.executableURL = URL(fileURLWithPath: args[2])
        child.arguments = Array(args.dropFirst(3))
        child.standardOutput = FileHandle.nullDevice
        child.standardError = FileHandle.standardError
        let start = mach_absolute_time()
        try child.run()
        detector.started(pid: child.processIdentifier, ticks: start)
        do {
            let clock = ContinuousClock()
            let deadline = clock.now + .seconds(45)
            while detector.foundAt == nil && child.isRunning && clock.now < deadline {
                try await Task.sleep(for: .milliseconds(20))
            }
            guard let end = detector.foundAt else {
                throw ProbeFailure("No visible matching document text in 45 seconds, or the app exited.")
            }
            try await stream.stopCapture()

            var timebase = mach_timebase_info_data_t()
            mach_timebase_info(&timebase)
            var result: [String: Any] = [
                "displayMs": Double(end - start) * Double(timebase.numer) / Double(timebase.denom) / 1e6,
            ]
            if args[1] == "memory" {
                try await Task.sleep(for: .seconds(5))
                result["footprintAfter5s"] = try footprintTree(child.processIdentifier)
            }
            await stop(child)
            print(String(decoding: try JSONSerialization.data(withJSONObject: result), as: UTF8.self))
        } catch {
            try? await stream.stopCapture()
            await stop(child)
            throw error
        }
    }

    private static func stop(_ child: Process) async {
        guard child.isRunning else { return }
        child.terminate()
        for _ in 0..<30 where child.isRunning { try? await Task.sleep(for: .milliseconds(100)) }
        if child.isRunning { kill(child.processIdentifier, SIGKILL) }
        child.waitUntilExit()
    }

    private static func footprintTree(_ root: pid_t) throws -> [[String: UInt64]] {
        let ps = Process()
        let output = Pipe()
        ps.executableURL = URL(fileURLWithPath: "/bin/ps")
        ps.arguments = ["-axo", "pid=,ppid="]
        ps.standardOutput = output
        try ps.run()
        let data = output.fileHandleForReading.readDataToEndOfFile()
        ps.waitUntilExit()
        guard ps.terminationStatus == 0 else { throw ProbeFailure("Could not enumerate the app process tree.") }

        var children: [pid_t: [pid_t]] = [:]
        for line in String(decoding: data, as: UTF8.self).split(separator: "\n") {
            let ids = line.split(whereSeparator: \.isWhitespace).compactMap { pid_t($0) }
            if ids.count == 2 { children[ids[1], default: []].append(ids[0]) }
        }
        var queue = [root]
        var samples: [[String: UInt64]] = []
        while let pid = queue.popLast() {
            var usage = rusage_info_v4()
            let status = withUnsafeMutableBytes(of: &usage) {
                proc_pid_rusage(pid, RUSAGE_INFO_V4, $0.baseAddress!.assumingMemoryBound(to: rusage_info_t?.self))
            }
            guard status == 0 else { throw ProbeFailure("Process \(pid) disappeared or its footprint was unavailable.") }
            samples.append(["pid": UInt64(pid), "physicalBytes": usage.ri_phys_footprint, "rssBytes": usage.ri_resident_size])
            queue.append(contentsOf: children[pid] ?? [])
        }
        return samples
    }
}
