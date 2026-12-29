// Query Launch Services without opening Finder or changing a system default.
import AppKit
import UniformTypeIdentifiers

let args = CommandLine.arguments
let old = URL(fileURLWithPath: args[2]).resolvingSymlinksInPath()
let new = URL(fileURLWithPath: args[3]).resolvingSymlinksInPath()
let note = URL(fileURLWithPath: args[1])
let diagnostic = args[4] == "diagnose"
let extensions = diagnostic ? ["md"] : ["md", "markdown", "mdown", "mkd", "mdx"]
for ext in extensions {
    let file = note.deletingPathExtension().appendingPathExtension(ext)
    if ext != "md" { try FileManager.default.copyItem(at: note, to: file) }
    defer { if ext != "md" { try? FileManager.default.removeItem(at: file) } }
    var options = [String]()
    var found = false
    for _ in 0..<50 {
        options = NSWorkspace.shared.urlsForApplications(toOpen: file).map { $0.resolvingSymlinksInPath().path }
        found = options.contains(old.path) && (options.contains(new.path) == (args[4] == "1"))
        if found { break }
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
    }
    let type = try file.resourceValues(forKeys: [.contentTypeKey]).contentType?.identifier ?? "unknown"
    let description = "\(ext) type=\(type) old=\(old.path) new=\(new.path) expected=\(args[4]) match=\(found) choices=\(options)\n"
    FileHandle.standardError.write(Data(description.utf8))
    if diagnostic { continue }
    guard found, let selected = NSWorkspace.shared.urlForApplication(toOpen: file) else {
        FileHandle.standardError.write(Data("Missing Open With choice or default for \(ext)\n".utf8))
        exit(1)
    }
    print(ext, selected.resolvingSymlinksInPath().path)
}
