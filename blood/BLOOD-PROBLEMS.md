# Problems met in Blood 0.0.23

Local notes. Nothing here has been reported. Each entry: what happens, the smallest example, what we do instead.

## Desktop secondary clicks and the two-window wait

Attach `v.on_input` to a label and right-click it in a standard Mac window.
No `Down` reaches the handler. This is a documented limit. In
`pkg/ui/mac/shell_mac.m`, the right-button branch calls `[NSApp sendEvent:e]`
without enqueuing `EV_DOWN`. The menu spike uses an app-local event monitor
and looks up the presented node rectangle in Blood.

Declare two `sh.window` entries with no timers and one `sh.fd`. Even with
`r.set_idle_wait_ms(60000)`, `compute_wait_ms` in `pkg/ui/app/runner.blood`
caps the wait at `ACTIVE_WAIT_MS` (16 ms). This is deliberate. An FD wake
avoids a menu polling timer but cannot remove the runner's own periodic wake.

## macOS menu lookup

After opening a standard window, `[NSApp.mainMenu itemWithTitle:@"Edit"]`
returned nil here. The top items created by `build_native_menus` all had
the title `NSMenuItem`. Their submenus had the intended titles. In the
spike, copying `item.submenu.title` to each top item's `title` let the
driver find Edit and preserved the original responder actions.
