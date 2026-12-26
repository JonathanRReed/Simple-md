# Mac ui

The base is Blood f3fc22cb0beab5bef698feaf274a7d472deb61af, copied in
`f4ad0b2`. Keep the MIT license, Unicode license and third-party notices.

* Workspace and package.blood. Drop the unused inbox packages and other
  platform link commands. Keep linux/wayland_stubs.c for the Mac link and
  ios/surface.blood for the shared routing tests. Resolve abi and the
  test dependency verify with Blood 0.0.23. Run `./bloodw pkg lock` in
  blood before the first check. Run `spikes/host/test.sh` through mac-slot
  for the UI tests and a headless menus build with workspace dependencies.
