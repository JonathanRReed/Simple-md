# Native menus in SimpleMD Blood

Preliminary report. See [STATUS.md](STATUS.md) for behavior checks and remaining measurements.

## What the bridge owns

Extend the menu bar after the first `Runner.next`. Keep App, Edit, View and
Window. Insert File, Format and Help, and add a checkable item to View.
Blood supplies titles, key equivalents, tags and state in `menus.blood`.
Open adds a fixture to Open Recent. The other document commands demonstrate
routing. They don't read or change files.

In Blood 0.0.23, `pkg/ui/mac/shell_mac.m` creates the bar once in
`ensure_app_initialized`. A second window doesn't recreate it. AppKit
maintains the window list. Blood keeps references to the original Edit
submenu and Close item. It skips that Edit object when looking up shortcuts
for a Blood field. Clicking an Edit item goes through the responder chain
and the Metal view emits the corresponding command key. On a change of
the key window's `tabbed` flag, Blood changes Close and Cmd+W to Close
Window and Cmd+Shift+W or back. Both spike windows use the default flag.
Replacing Edit or moving Close would break those assumptions.

`Runner.window_handle` and the C function `blood_mac_nswindow` in
`pkg/ui/mac/ui_abi.h` identify the two windows. A local AppKit monitor
takes right downs and Control-left downs forwarded by standard windows.
It converts window base coordinates to top-left content points. Backing
pixels never enter the calculation. The spike uses Blood's default UI zoom
and no hosted overlays. Blood handles some overlays without calling AppKit.

The monitor writes a fixed-size record to a nonblocking pipe. A `Shell.fd`
message wakes the loop. Blood uses `find_slot`, `take_slot` and
`restore_slot` to read the last presented `Scene.rect_of` values and check
the scroll viewport. These slot helpers are public but documented as
runner internals. Each fixture has one heading, link and table. A full editor
would need block IDs and precise text spans. The popup carries the clicked
window even when it isn't key. A bar action captures the current key window.
Both go through the pipe and `Runner.send` into `update`. On pipe overflow
the spike logs an error and loses the action. A production queue needs
backpressure.

## Integration probes

These are API and construction checks. No document association, drop,
print job, extension, update or system setting changed.

| Capability | Verdict and cost |
| --- | --- |
| Tray | Yes, small. Retain an NSStatusItem, give it a menu and remove it on exit. |
| Finder, running | Yes with a delegate adapter, medium. Declare Markdown in the bundle and forward application:openURLs: while preserving Blood's quit and reopen handlers. The stock delegate has no such method. |
| Finder, cold | Unproven, high. Blood sets its delegate then calls finishLaunching inside the first open. Try a will-finish observer registered before that call, buffer URLs until the runner is ready and test a real bundle. Attaching with the menu is too late. |
| File drops | Yes, medium. Use an NSDraggingDestination view for file URLs and convert drop coordinates. A registered type alone won't deliver a drop. |
| Native tabs | Yes at the AppKit level, medium. Explicitly group windows and check focus, detach and Close. Blood disables automatic tabbing. Its tabbed flag changes shortcuts. |
| Share | Yes, small. Anchor an NSSharingServicePicker to a content rectangle and retain its delegate. |
| Print | Yes, larger. NSPrintOperation needs a paginated drawing view or PDF for the document. The Metal viewport covers only the visible page. |
| Spelling | Yes, medium. Map NSSpellChecker UTF-16 ranges to Blood byte offsets and discard stale results. |
| Dark mode | Yes, small. Observe NSApp.effectiveAppearance and update the Blood theme. The shell forces a window appearance. |
| Services | Yes, medium. Set NSApp.servicesMenu and implement selection exchange on the responder chain. |
| Quick Look | Yes, separate target, high. Xcode's macOS Quick Look Preview Extension template has Objective-C and Swift providers, com.apple.quicklook.preview and QLSupportedContentTypes. Embed and sign the appex. Test registration with pluginkit and previews with qlmanage. The active developer directory is CommandLineTools. DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer resolves xcodebuild. |
| Updating | Yes with a dependency, high. No updater class in this executable. [Sparkle setup](https://sparkle-project.org/documentation/) requires an embedded framework, release keys and an appcast. Test on a separately packaged build. |
