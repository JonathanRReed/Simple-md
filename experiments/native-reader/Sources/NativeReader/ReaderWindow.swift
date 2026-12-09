import AppKit

@MainActor
final class ReaderWindow: NSObject, NSApplicationDelegate, NSTextViewDelegate {
    private let initialURL: URL?
    private let window = NSWindow(
        contentRect: NSRect(origin: .zero, size: TextLayout.viewport),
        styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: true
    )
    private let scroll = NSScrollView()
    private var textView: NSTextView?
    private var layout: TextLayout?
    private var reading: ReadingFile?
    private var poll: Timer?

    init(url: URL?) {
        initialURL = url
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        installMenu()
        window.contentView = scroll
        scroll.hasVerticalScroller = true
        scroll.autohidesScrollers = true
        scroll.borderType = .noBorder
        replaceDocument(with: NSAttributedString())
        window.title = "Native Reader"
        window.center()
        if let initialURL { show(initialURL) }
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        poll = Timer.scheduledTimer(withTimeInterval: 0.4, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated { self?.follow() }
        }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    @objc private func openDocument() {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = false
        panel.canChooseDirectories = false
        panel.beginSheetModal(for: window) { [weak self] response in
            if response == .OK, let url = panel.url { self?.show(url) }
        }
    }

    private func show(_ url: URL) {
        let document = ReadingFile(url: url)
        do {
            guard let text = try document.refresh() else { return }
            reading = document
            replaceDocument(with: text)
            window.title = url.lastPathComponent
        } catch {
            let alert = NSAlert(error: error)
            alert.messageText = "Could not open \(url.lastPathComponent)"
            alert.beginSheetModal(for: window)
        }
    }

    private func follow() {
        // An editor can briefly remove the path while saving. Keep the last readable revision.
        guard let text = try? reading?.refresh(), let view = textView else { return }
        let position = scroll.contentView.bounds.origin
        let selection = view.selectedRange()
        view.textStorage?.setAttributedString(text)
        let start = min(selection.location, text.length)
        view.setSelectedRange(NSRange(location: start, length: min(selection.length, text.length - start)))
        scroll.contentView.scroll(to: scroll.contentView.constrainBoundsRect(
            NSRect(origin: position, size: scroll.contentView.bounds.size)
        ).origin)
        scroll.reflectScrolledClipView(scroll.contentView)
    }

    private func replaceDocument(with text: NSAttributedString) {
        let size = scroll.contentSize
        let layout = TextLayout(text, width: max(1, size.width - 2 * TextLayout.inset.width))
        let view = NSTextView(frame: NSRect(origin: .zero, size: size), textContainer: layout.container)
        view.isEditable = false
        view.isSelectable = true
        view.usesFindBar = true
        view.isIncrementalSearchingEnabled = true
        view.isVerticallyResizable = true
        view.autoresizingMask = [.width]
        view.textContainerInset = TextLayout.inset
        view.minSize = NSSize(width: 0, height: size.height)
        view.maxSize = NSSize(width: CGFloat.greatestFiniteMagnitude, height: CGFloat.greatestFiniteMagnitude)
        layout.container.widthTracksTextView = true
        view.delegate = self
        scroll.documentView = view
        textView = view
        self.layout = layout
        window.makeFirstResponder(view)
    }

    func textView(_ textView: NSTextView, clickedOnLink link: Any, at charIndex: Int) -> Bool {
        guard let url = (link as? URL) ?? (link as? String).flatMap({ URL(string: $0) }),
              Markdown.allowedLink(url) else { return true }
        if url.absoluteString.hasPrefix("#") {
            guard let id = url.absoluteString.dropFirst().removingPercentEncoding,
                  let storage = textView.textStorage else { return true }
            storage.enumerateAttribute(Markdown.headingID, in: NSRange(location: 0, length: storage.length)) { value, range, stop in
                if value as? String == id {
                    textView.scrollRangeToVisible(range)
                    stop.pointee = true
                }
            }
        } else {
            NSWorkspace.shared.open(url)
        }
        return true
    }

    private func installMenu() {
        let main = NSMenu()
        NSApp.mainMenu = main

        func menu(_ title: String) -> NSMenu {
            let item = NSMenuItem()
            main.addItem(item)
            let submenu = NSMenu(title: title)
            item.submenu = submenu
            return submenu
        }

        menu("Native Reader").addItem(withTitle: "Quit Native Reader", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let file = menu("File")
        file.addItem(withTitle: "Open…", action: #selector(openDocument), keyEquivalent: "o").target = self
        file.addItem(withTitle: "Close", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")

        let edit = menu("Edit")
        edit.addItem(withTitle: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        edit.addItem(withTitle: "Select All", action: #selector(NSResponder.selectAll(_:)), keyEquivalent: "a")
        let find = #selector(NSTextView.performTextFinderAction(_:))
        edit.addItem(withTitle: "Find…", action: find, keyEquivalent: "f").tag = NSTextFinder.Action.showFindInterface.rawValue
        edit.addItem(withTitle: "Find Next", action: find, keyEquivalent: "g").tag = NSTextFinder.Action.nextMatch.rawValue
        let previous = edit.addItem(withTitle: "Find Previous", action: find, keyEquivalent: "g")
        previous.tag = NSTextFinder.Action.previousMatch.rawValue
        previous.keyEquivalentModifierMask = [.command, .shift]
    }
}
