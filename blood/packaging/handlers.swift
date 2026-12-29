// One process per observation, so the Launch Services view isn't cached
// between installer actions. Only "choose" writes, on a disposable runner.
import AppKit
import UniformTypeIdentifiers

let args = CommandLine.arguments
let old = URL(fileURLWithPath: args[2]).resolvingSymlinksInPath()
let new = URL(fileURLWithPath: args[3]).resolvingSymlinksInPath()
let note = URL(fileURLWithPath: args[1])
let mode = args[4]
let snapshot = mode == "snapshot" || mode == "choose"
let extensions = mode == "diagnose" ? ["md"] : ["md", "markdown", "mdown", "mkd", "mdx"]
var results = [String: [String: Any]]()
var requests = [String: String]()

func log(_ text: String) {
    FileHandle.standardError.write(Data((text + "\n").utf8))
}

func choose(_ file: URL, _ type: UTType) -> String {
    let env = ProcessInfo.processInfo.environment
    guard env["GITHUB_ACTIONS"] == "true", env["BLOOD_RUNNER"] == "github-hosted",
          env["GITHUB_JOB"] == "macos-install", env["RUNNER_OS"] == "macOS",
          old.path.hasPrefix(NSHomeDirectory() + "/Applications/Handler trial "),
          Bundle(url: old)?.bundleIdentifier == "com.jonathanreed.simplemd",
          type.isDynamic || ["net.daringfireball.markdown", "public.markdown",
            "com.jonathanreed.simplemd.mdx", "com.fluxmarkdown.mdx"].contains(type.identifier)
    else { return "refused outside the runner fixture or unrelated type" }
    var reply: String?
    NSWorkspace.shared.setDefaultApplication(at: old, toOpenContentTypeOfFileAt: file) { error in
        DispatchQueue.main.async {
            reply = error.map { "error: \($0)" } ?? "accepted"
        }
    }
    let deadline = Date(timeIntervalSinceNow: 10)
    while reply == nil && Date() < deadline {
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
    }
    return reply ?? "no reply in 10 seconds"
}

for ext in extensions {
    let file = note.deletingPathExtension().appendingPathExtension(ext)
    if ext != "md" { try FileManager.default.copyItem(at: note, to: file) }
    defer { if ext != "md" { try? FileManager.default.removeItem(at: file) } }
    let content = try file.resourceValues(forKeys: [.contentTypeKey]).contentType
    let type = content?.identifier ?? "unknown"
    if mode == "choose", let content, requests[type] == nil {
        requests[type] = choose(file, content)
    }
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
                        "old": options.contains(old.path), "new": options.contains(new.path),
                        "request": requests[type] ?? "not requested"]
        continue
    }
    log("\(ext) type=\(type) default=\(selected ?? "(none)") expected=\(mode) match=\(found) choices=\(options.prefix(3))")
    if mode == "diagnose" { continue }
    guard found, let selected else {
        log("Missing Open With choice or default for \(ext)")
        exit(1)
    }
    print(ext, selected)
}
if snapshot {
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: results))
}
