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
