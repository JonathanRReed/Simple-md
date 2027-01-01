# SimpleMD's copy of ui

Start with Blood v0.0.29, commit `e81cbcb1b714fe58b5f7105029795fb684385674`,
under `pkg/ui`. Keep the MIT and Unicode licenses and third-party notices.

## What to copy

* Leave out Android, desktop, examples, inbox, terminal, web, the upstream
  Windows and Linux hosts and their platform tests. Omit AndroidViewHost
  from the shared host declarations. Keep `linux/wayland_stubs.c` for the
  Mac link and only `ios/surface.blood` from the iOS host. Omit the
  standalone `app/guide_tests.blood` main. The Wayland and scale tests use
  the helpers in `linux_probe_tests.blood` from Blood's Linux shell tests.
* Use Blood dependencies for abi, color, gpu, motion and verify. Keep our
  GTK host in `linux/` and the app's Windows host. Refresh `package.lock`
  and `app/alone.lock` when those dependencies change.

## What to carry forward

* The host table grows to 65,535 windows. Hidden editors use handles with
  zero in the low 16 bits. The Mac runner checks all inboxes before sleeping,
  so two idle windows can wait as long as one. Keep test 7c.
* Blood routes right and middle clicks. Keep Control-click and the AppKit
  click count in bits 18 through 31. Zero uses the scene's click tracker.
  Document windows keep the old wheel, zoom limit, shortcuts and focus.
  The app handles raw events and sends its own accessibility announcements.
  `DocumentWord` keeps cursor movement and deletion consistent in the editor
  and the filter fields. For example, 1920×1080 is still one word.
* Blood now grows its text buffers for ordinary fields. Keep `mac/client.blood`
  and `mac/editor*.inc` for the editor. A main-thread callback connects the
  UTF-16 mirror to the Blood queue. Keep the original selection, marked range
  and clauses separate. A fresh substring read validates a stale replacement.
  Drain before external edits, retain refused edits and recount after removing
  NULs. Paste and dictation use the same queue.
* Keep heading levels in `pos_in_set`, AXHeading on macOS 26 and the older
  static text fallback. Blood supplies Image and RadioButton. Keep Table,
  Cell and Link in sync with the C header and GTK role table.
* Document windows share one renderer, image IDs and display mode. Bind the
  layer for each submission and release frame resources except during capture.
  Keep CPU paint, hidden tab suspension, resize retries, deferred menus and
  display links. Face 255 draws lines shaped by mactext. In `app/draw.blood`,
  write its baseline in sixteenths on all hosts, even though Blood now uses
  64ths for fonts. Round SF Symbol sizes to sixteenths too. Blood grows the Metal
  atlases and uploads directly on unified memory. The CPU uses fixed dimensions.
  Window text keeps the previous quarter-pixel rounding and CoreGraphics
  quantization. Direct Metal clients use Blood's new rounding.

## Checks

Run `./bloodw pkg lock`, then `./bloodw check` and `./app/alone check app`.
Use the Mac queue for `spikes/host/test.sh` batches 0 through 5. The suite
stages matching source fixtures from the package cache. Batch 0 needs the
Metal compiler for the shader check. Batch 3 includes native window tests.
Use `bash spikes/input/run.sh` for headless input. Compare light and dark
renders with both CPU and Metal. Check shared atlases with
`app/proof/atlases.py` and run the window proofs for menus,
composition, focus, tabs and accessibility when the Mac is free.
