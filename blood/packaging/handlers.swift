// One process per observation, always querying the file's actual default.
import AppKit
import UniformTypeIdentifiers

let args = CommandLine.arguments
let old = URL(fileURLWithPath: args[2]).resolvingSymlinksInPath()
let new = URL(fileURLWithPath: args[3]).resolvingSymlinksInPath()
let note = URL(fileURLWithPath: args[1])
let mode = args[4]

func log(_ text: String) {
    FileHandle.standardError.write(Data((text + "\n").utf8))
}

// A normal foreground launch must not use --window-drive, which intentionally
// stops on activation. Request ordinary Quit from this exact disposable copy.
if mode == "quit-trial" {
    let env = ProcessInfo.processInfo.environment
    guard env["GITHUB_ACTIONS"] == "true", env["BLOOD_RUNNER"] == "github-hosted",
          env["GITHUB_JOB"] == "macos-install", env["RUNNER_OS"] == "macOS",
          new.path.hasPrefix(NSHomeDirectory() + "/Applications/Handler trial "),
          new.lastPathComponent == "SimpleMD Blood.app" else { exit(2) }
    let deadline = Date(timeIntervalSinceNow: 10)
    while Date() < deadline {
        let matches = NSRunningApplication.runningApplications(withBundleIdentifier: "com.jonathanrreed.simplemd-blood")
            .filter { $0.bundleURL?.resolvingSymlinksInPath().path == new.path && !$0.isTerminated }
        if matches.count == 1, let app = matches.first, app.isFinishedLaunching {
            RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.5))
            guard !app.isTerminated else { exit(1) }
            log("Normal open -a finished launching pid=\(app.processIdentifier) active=\(app.isActive)")
            let requested = app.terminate()
            let limit = Date(timeIntervalSinceNow: 10)
            while !app.isTerminated && Date() < limit {
                RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
            }
            log("Quit requested=\(requested), exited=\(app.isTerminated)")
            exit(app.isTerminated ? 0 : 1)
        }
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
    }
    log("The trial copy did not finish launching at \(new.path)")
    exit(1)
}

let snapshot = mode == "snapshot"
var results = [String: [String: Any]]()
for ext in ["md", "markdown", "mdown", "mkd", "mdx"] {
    let file = note.deletingPathExtension().appendingPathExtension(ext)
    if ext != "md" { try FileManager.default.copyItem(at: note, to: file) }
    defer { if ext != "md" { try? FileManager.default.removeItem(at: file) } }
    let type = try file.resourceValues(forKeys: [.contentTypeKey]).contentType?.identifier ?? "unknown"
    var options = [String]()
    var found = false
    for _ in 0..<(snapshot ? 1 : 50) {
        options = NSWorkspace.shared.urlsForApplications(toOpen: file).map { $0.resolvingSymlinksInPath().path }
        found = options.contains(old.path) && (options.contains(new.path) == (mode == "1"))
        if found || snapshot { break }
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
    }
    let selected = NSWorkspace.shared.urlForApplication(toOpen: file)?.resolvingSymlinksInPath().path
    if snapshot {
        results[ext] = ["type": type, "default": selected ?? "(none)", "choices": Array(options.prefix(3)),
                        "old": options.contains(old.path), "new": options.contains(new.path)]
        continue
    }
    log("\(ext) type=\(type) default=\(selected ?? "(none)") expected=\(mode) match=\(found) choices=\(options.prefix(3))")
    guard found, let selected else {
        log("Missing Open With choice or default for \(ext)")
        exit(1)
    }
    print(ext, selected)
}
if snapshot {
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: results))
}
