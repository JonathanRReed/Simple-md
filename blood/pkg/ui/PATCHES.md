# Mac ui

The base is Blood f3fc22cb0beab5bef698feaf274a7d472deb61af, copied in
`f4ad0b2`. Keep the MIT license, Unicode license and third-party notices.

* Workspace and package.blood. Drop the unused inbox packages and other
  platform link commands. Keep linux/wayland_stubs.c for the Mac link and
  ios/surface.blood for the shared routing tests. Resolve abi and the
  test dependency verify with Blood 0.0.23. Run `./bloodw pkg lock` in
  blood before the first check. Run batches 0 to 5 of `spikes/host/test.sh N` through mac-slot
  for the UI tests and a headless menus build with workspace dependencies.
* app/runner.blood. Live Mac windows share NSApp and check all inboxes
  before a blocking poll. Let two quiet windows use the same idle wait as
  one. Keep the 16 ms fallback elsewhere. The 7c case in
  app/runner_internal_tests.blood checks idle and dirty secondary windows.
  The host spike counts loop returns and task interrupt wakes.
* Drop app/guide_tests.blood. This standalone example declares a main
  that provides WindowHost, which Blood rejects once a workspace app
  depends on ui.app. It contains no tests. Check both packages with
  `./bloodw check pkg/ui/ spikes/host/app`.
* Tests only. spikes/host/suite.sh stages upstream source fixtures in
  a temporary copy for tests that compare backends. Batch 0 builds menus
  against local dependencies and compares its image at 2x. The other
  batches split native compiler work to limit memory.
* Mac pointer events. Route right, Control-left and middle presses over
  Metal to the existing button decoder. Carry AppKit click counts in
  bits 18 to 31 and keep the scene tracker for hosts that send zero.
* MacClient in mac/client.blood, shell_mac.m and editor*.inc. A full-view
  editor can opt into a Blood-owned queue and publish measured rows for
  NSTextInputClient and AXTextArea. AppKit holds a UTF-16 mirror. Blood
  splices changed ranges, handles composition and retains rejected requests.
  Take and return the box on the main thread, outside AppKit calls. Drain
  before external edits. Stock fields keep their existing event ABI.
* Preserve the original selection separately from the marked replacement
  when an external Delta moves both. Keep unaffected clause runs on partial
  updates and refuse split selections. Only a fresh substring read clears
  the stale flag before an explicit replacement.
* spikes/input exercises the local Mac client on pkg/text. Its run.sh
  stages both packages under build so the root workspace stays unchanged.
* Pass the editor callback when attaching the view, as poll_live does.
  This keeps the standalone Objective-C smoke test and apps without an
  editor linkable without a Blood editor symbol.
* The input spike shapes large lines in pages, tests scrolling into a
  5 MB line and keeps a drag anchor. Command-Shift-V inserts the next
  refused input at the chosen point without replacing existing text.
* MacClient.paste sends the complete clipboard value through the same
  queue as insertText. The spike injects 5 MB after clipboard decoding
  and checks the bytes without reading the user's pasteboard. Refresh
  candidate coordinates after publishing the new layout.
* spikes/input/RESULT.md records the queued runs, host diff counts,
  reproduction commands and checks that need a person.
* Prepared text (mac/ui_abi.h, metal_mac.m). An app that shapes whole
  paragraphs itself can draw them: a TextRun with face 255 names a text and
  a line of it, and the function set with ui_metal_set_prepared hands over
  the fonts, glyphs and places. They use the same atlas, clips and order as
  all other text. pkg/mactext is the only user.
* a11y.blood, ui_host_abi.h and mac/a11y_mac.m. Add link, image, table
  and cell roles after the existing values. For headings only, pos_in_set
  carries the level, 1 to 6. On macOS 26 and later use AXHeading. Older
  systems keep the static text and the heading role description.
  app/proof/window reads the Metal view's accessibility children in process.
* mac/metal_mac.m. Start the icon atlas at 512 square and keep the
  single growth step to 2048. The old and new light renders of alerts
  and lists from app/proof/compare.py had zero changed pixels with
  `magick compare -metric AE`. The full atlas growth path was not tested.

* Document windows opt in with `blood_ui_prepare_documents`. This requires a
  single main thread for all windows, one display mode per process, and a shared
  image ID space. Ordinary UI clients keep separate renderers and frame replay.
  A worker opens the pipelines and clears the monochrome atlas. The app uses
  full-width glyph shelves with fewer rows until a larger page needs them.
  Submissions bind the target window's layer and size. Metal retains submitted
  buffers until completion. The shell drops its frame references immediately.
  Only an explicit driver capture holds an offscreen texture for readback.
  `app/proof/atlases.py` checks fresh and shared renders of Latin, Chinese and
  emoji text. `app/proof/picker` checks tab switches in an inactive window.

* `mac_request` drops NULs from inserted and marked text and counts its units
  again. Dropped text and services can bring one, and a text file can't hold it.
