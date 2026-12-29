// Query Launch Services without opening Finder or changing a system default.
import AppKit

let args = CommandLine.arguments
let old = URL(fileURLWithPath: args[2]).resolvingSymlinksInPath()
let new = URL(fileURLWithPath: args[3]).resolvingSymlinksInPath()
let note = URL(fileURLWithPath: args[1])
for ext in ["md", "markdown", "mdown", "mkd", "mdx"] {
    let file = note.deletingPathExtension().appendingPathExtension(ext)
    if ext != "md" { try FileManager.default.copyItem(at: note, to: file) }
    defer { if ext != "md" { try? FileManager.default.removeItem(at: file) } }
    var found = false
    for _ in 0..<50 {
        let options = NSWorkspace.shared.urlsForApplications(toOpen: file).map { $0.resolvingSymlinksInPath().path }
        if options.contains(old.path) && (options.contains(new.path) == (args[4] == "1")) {
            found = true
            break
        }
        Thread.sleep(forTimeInterval: 0.1)
    }
    precondition(found, "Missing Open With choice for \(ext)")
    guard let selected = NSWorkspace.shared.urlForApplication(toOpen: file) else {
        fatalError("No default editor for \(ext)")
    }
    print(ext, selected.resolvingSymlinksInPath().path)
}
