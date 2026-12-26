# Native menus in SimpleMD Blood

**Yes for menus.** Extend Blood's native bar. Keep context menus in the
bridge. For the full editor I recommend B, a pinned copy of the Mac host
with a small patch set. The input client, accessibility tree and draw
queue already live there. Replacing all three from outside would require
a second text responder and coordination with the original host.

The bridge uses public AppKit calls and Blood's C window accessor. No
swizzling or private API. Count 118 implementation lines through the
command handler including its closing @end, plus 12 header lines through
sm_menu_stop. That is 130 lines excluding the driver, counting blanks
and the test switch. The files total 286 and 15 lines with tests.

## Queued result

Run once in `blood/spikes/menus` on Apple M4 Pro, macOS 27.4 build
26D5036g, Blood 0.0.23, source `aeb44de`. One-minute load averages before
and after the measurement were 10.81 and 12.33. The script builds with
`--dev`, ARC, Wall, Wextra and Werror. It runs the unit tests, headless
render, two-window driver and single-window measurement.

```sh
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 180 -- ./run.sh
```

```text
ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0
passed geometry at 1x
passed geometry at 2x
Edit passed
menus passed
100 menu actions, nearest rank ms, p50 0.204 p95 0.534 max 9.303
single idle 61.108 s cpu 0.0081% interrupt_wakes=26 platform_idle_wakes=0
```

[Run output](run.txt) and [100 raw samples](actions.txt). Each sample
invokes Open with performActionForItemAtIndex after a 20 ms dispatch delay.
The clock starts just before the native handler writes the pipe and stops
at the start of the Blood update callback. It excludes the user's gesture,
menu navigation and painting. The test schedules the next action after
the previous update. A one-second settling period precedes the 60-second
idle timer. The timer returned late. CPU is process clock time divided by
actual wall time, expressed as a percentage of one core. TASK_POWER_INFO
reported 0.43 interrupt wake-ups per second and no platform idle wake-ups.
These are kernel counters, not a count of every run loop iteration.

No frame request or repeating timer drives the idle menu. Two windows
change the result. The runner caps multi-window waits at 16 ms in
`app/runner.blood:1239`. The short two-window check saw 1.107% CPU
over 1.009 seconds. That sample is too short to predict steady-state cost.

[Initial menu](menu-initial.txt) and [changed menu](menu-changed.txt)
matched the queued tree walks byte for byte. The original top-level
titles read NSMenuItem. Copying the submenu titles fixed lookup.
Cmd+L locked window two and disabled Save. Open populated Open Recent,
Wrap Source Lines gained a checkmark and switching to window one restored
Lock for Review and Save. The Edit test used actual AppKit actions for
Select All, Copy, Cut, Paste and Undo. It routed the resulting host keys
through a Blood field with an in-memory clipboard to protect the Mac clipboard.

[Headless render](pictures/window.png). Both backing scales passed
scroll and clip checks in two windows. In the live 2x driver, right-click
hit a heading and empty space in window one. Control-click at (50, 130)
hit the link in window two. A right-click there after a 50-point scroll
hit its table. All events stayed in process.

## While a popup tracks

`sm_menu_popup` calls `popUpMenuPositioningItem:atLocation:inView:`
synchronously between Runner.next calls. AppKit runs a nested tracking
loop on the main thread. The delegate's tracking-mode NSTimer fired in
121 to 125 ms. No Blood draw callback or 20 ms timer advanced inside any
of the four popups. This measures the application callbacks, not display
refreshes. The first popup entered and left with 10 draws and zero ticks.
The next update had one tick. The four tick transitions were 0 to 1,
1 to 2, 2 to 3 and 13 to 14. Drawing resumed between popups.

That is correct for elapsed-time animation. At `app/runner.blood:1551`
the runner advances the deadline by all elapsed intervals and queues
one overdue message. A counter incremented once per tick falls behind.
Use elapsed time for progress. The test delegate cancelled and fired
the item before returning. Action delays were 245.777 and 243.516 ms
with animated dismissal, 4.293 and 4.667 ms without. These pairs include
nested-loop exit time and do not predict a physical menu selection.

A tracking timer alone cannot step the existing runner. Its state belongs
to Blood. A popup could hand off exclusive ownership to a nonblocking
Blood callback with a recursion guard and deferred close handling.
The menu bar can already be inside Runner.next during AppKit dispatch.
Calling next recursively there would reuse borrowed state and parked
windows. The guarded live callback in `mac/shell_mac.m:666` and
`window/shell.blood:391` handles retained relayout, not arbitrary update
messages. The timer experiment proves the callback runs. A safe full
step needs the ownership changes estimated below.

## Which Mac host to keep

Estimates are changed lines, excluding tests and shared editor logic.
Paths below are relative to pkg/ui. A uses our native bridge and Blood
loop. B pins the ui package and replaces its Mac sources in the manifest
so only one host links. Keep upstream diffs separate. Both need Blood
document offsets, revision checks and a renderer that exposes text bounds.

| Requirement | A beside stock ui | B with local Mac host | Upgrade risk |
| --- | --- | --- | --- |
| Replacement and long commits | 250 to 450. Host an NSTextInputClient sibling and send owned UTF-8 plus replacement range over a separate channel. shell_mac.m:3000 requires a visible sibling above Metal and first responder status. | 130 to 250. Fix insertText and setMarkedText at shell_mac.m:1641 and 1718. Replace the fixed ui_ime.h slots with owned payloads and expose length and range to the Blood reader. | A depends on sibling routing and overlay order. B must track the event ABI and lifetime of queued commits. Raising the 1024-byte cap alone still truncates. |
| Surrounding text | 100 to 200 more in the sibling. Supply a revisioned text snapshot, UTF-16 selection and caret geometry. | 80 to 160 in shell_mac.m and a snapshot setter. Extend the marked-only substring query at 1820 and range geometry. | Both must reconcile provisional text. B must recheck cursor conventions on updates. |
| VoiceOver | 220 to 420. Expose one native text area via the sibling, avoid a duplicate Blood accessibility node, implement range queries, setters and notifications. | 160 to 320 in mac/a11y_mac.m, role mapping and Blood accessibility declarations. Lines 215 onward currently read focused field selection. Add text area, writable selection, string and bounds for range. | A risks duplicate focus and children. B tracks role IDs, action ABI and tree diffs. |
| Secondary clicks | Already demonstrated in the 130-line menu bridge. | 40 to 90 for event translation in shell_mac.m:3250 and host decoding in window/core.blood. Retain the menu presenter. | A misses overlay events consumed before sendEvent. B must preserve button, control-click and drag ownership. |
| Drawing during menus | 150 to 300 for popup-only callback ownership in the bridge and Blood loop. No safe general runner reentry for bar menus. | 200 to 400 across shell_mac.m, window/shell.blood and app/runner.blood. Extend the guarded modal path for a leased render step. Schedule app timers separately if needed. | Both must retest nested close and resize. B depends on parked session layout. A shell-only patch cannot run arbitrary updates. |
| Two main drawables | 20 to 50 to discover a CAMetalLayer and set its public property. No supported main-layer accessor or control of Blood's semaphore. | One line at mac/metal_mac.m:5362 for the layer. Check RING_COUNT at 45 and the semaphore at 5323 separately. Budget 30 to 80 for a configurable in-flight limit and diagnostics. | A can pick the wrong layer after a hierarchy change. B must retest stalls at nextDrawable and slot reuse. Two drawables do not guarantee two frames in flight. |
| Draw immediately on a key | 30 to 80 to wake the next turn after handled input in the Blood loop. Cannot interrupt the host's current event drain or force GPU submission. | 90 to 180 in shell_mac.m:3270 to 3373 and app/runner.blood. Yield after a complete key or IME batch, step dirty windows before another wait and check submission in metal_mac.m:6082. | A depends on event batching. B must preserve IME ordering, fairness and GPU backpressure. Measure key-to-present before enabling. |

B should start with the text input fix. Keep the tested menu bridge.
Do not change the draw queue on these measurements alone. A local host
means carrying patches against about 14,600 lines in the three Mac files.
Rebase against a pinned revision and rerun input, accessibility, menu and
frame tests on each update.

## Manual checks

The riskiest unknown is native input and selection staying correct across
a long composition while focus or a menu changes. Exercise a real input
method and VoiceOver. Check two-finger secondary click, Control release,
keyboard shortcuts in a focused live field, real clipboard transfer,
popup positioning near screen edges, physical 1x displays and mixed-scale
moves. Check real click latency and menu-bar tracking separately. No
Accessibility or screen recording automation was used.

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
