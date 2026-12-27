# What a Blood port needs

## What compiled here

I used the pinned 0.0.23 compiler on an M4 Pro at 095f65a. The host
check of the app passed. This compiler rejects `check --target` as an
unknown flag. I used `build app.main --target TRIPLE --emit ir` for each
target, checked every IR triple and compiled each file with Clang for
that triple. The entry objects had the expected formats.

| Target | Object files | Format |
| --- | ---: | --- |
| aarch64-unknown-linux-gnu | 166 | ELF arm64 |
| x86_64-unknown-linux-gnu | 166 | ELF x86-64 |
| x86_64-pc-windows-msvc | 163 | COFF AMD64 |

All three sets contain definitions from app, code, diagram, mactext,
markdown, page, session, store, text and ui. This covers the Blood
code reachable from the app. It excludes tests, unused definitions,
native implementations and the runtime link. Windows Clang added its
MSVC version to the requested triple and warned about the override.
No executable ran on Linux or Windows.

Run once from blood. Load was 10.21, 8.53, 6.86 at entry and 11.19,
8.95, 7.08 at exit.

```sh
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 260 -- tools/target-objects
```

I repeated the object check with the instrumented app at d43163c.
The first Linux run found no paint definitions. The native adapter
calls the exported function, but IR emission alone did not retain it.
I added one explicit call from main in the throwaway copy. All three
targets then contained 14 paint definitions. The two Linux builds
each produced 167 objects and Windows produced 164. This checks the
CPU rasterizer too. Entry load was 12.69, 12.93, 11.29 and exit load
was 16.87, 13.75, 11.65. Run once with the following command.

```sh
READER_PAINT=objects ~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 290 -- python3 -B app/proof/measure.py
```

The app mirror rejects 15 session test definitions when asked to check
all of pkg. They provide store.Native in tests. The dependency grants
FFI. Use the session mirror as documented in BLOOD-PROBLEMS.md.

## Mac dependencies in this tree

The four manifests with Mac links are app, pkg/ui, pkg/mactext and
pkg/store. The store benchmark has a separate native parent. Search
for the service names below when changing an adapter.

| Boundary | Implementation and callers |
| --- | --- |
| Window and commands | app/native.blood declares Mac and Bell. app/native/app.m implements AppKit launch, tabs, window state, menus, events, pasteboard, drag and drop, spelling, file panels, file watching and wakeups. main, desk, menus, input, pane, picker, viewer, spelling, settings, work and drive use these services. Replace Finder labels, keyboard codes, the HOME fallback and slash-only path rules too. |
| Other AppKit services | app/native/find.inc, links.inc, picker.inc, review.inc and settings.inc handle search and replacement, path policy, navigation, conflicts and preferences. See search, links, picker, editor and settings. walk.inc, measure.inc and resources.inc and Mac tools in app/proof are test and measurement code. |
| Rendering and events | pkg/ui/mac/shell_mac.m, metal_mac.m, the embedded shaders and a11y_mac.m implement WindowHost. The host ABI in pkg/ui/host/abi.blood is shared. app/draw.blood names SF Symbols and submits prepared line handles. The optional CPU path uses pkg/ui/mac/paint.inc, paint_cache.inc and damage.h. The app exports sm_paint to call pkg/paint. A port needs its own buffer allocation, presentation and cache lifetime rules. |
| Editor | pkg/ui/mac/client.blood and editor*.inc implement MacTextHost, MacClient, the UTF-16 mirror, marked text and accessible rows. See app/editor, typing, source, input, voices, drive, desk and main. The client and prepared lines are local changes described in pkg/ui/PATCHES.md. |
| Fonts and images | pkg/mactext/mactext.blood, native/shape.m and native/picture.m supply CoreText, ImageIO, word boundaries, glyph data and picture decoding. See app/main, render, draw, photos, work and pane. pkg/page/shaper.blood already defines the portable contract. |
| Charts and output | app/chart.blood calls native/chart.m for advances and drawing. app/paper.blood and html.blood use native/paper.inc for image conversion, PDF pages, links, actual text and printing. |
| Files and recovery | pkg/store/mac.blood binds store.Disk to native/files.c. app/main.blood and journal_probe.blood select it. Replace Darwin stat fields, exclusive opens, descriptor path lookup, ACLs, extended attributes, birth dates, volume capability checks, renamex_np and full flush. pkg/store/bench/native/parent.c is test infrastructure. |
| Packaging | app/build-app, Info.plist and native/preview are Mac only. The Quick Look extension has a separate build. Keep it out of port tests. |

## Smallest host contract

Keep document bytes, editing, history, conflict decisions, layout and
command IDs in Blood. The host owns these operations.

1. Open, resize, scale, present, wake, poll and close a window. Return
   focus, pointer, wheel, key, drop, display and quit events. Report
   when a pixel buffer can be reused.
2. Offer the input method a versioned text range, selection and caret
   rectangle. Accept marked replacements, cancellation and commit.
   Convert native offsets at the boundary. Reject stale requests and
   refresh the range before retrying.
3. Read and write text, HTML and local picture data on the clipboard.
   Map menus, shortcuts, recent items, panels and user confirmations
   to commands. Keep link opening separate from rendering.
4. Resolve local paths, track file identity, watch changes and read
   through a stable handle. Create a private sibling exclusively, write
   all bytes, preserve metadata, flush, publish conditionally and sync
   the directory where supported. Keep recovery data until success.
   On a missing guarantee or a race, preserve both versions and report
   the conflict. Exercise symlinks, reparse points, hard links, network
   shares, stale handles, locked files and full disks.
5. Shape and break text, return hit positions and selection spans, and
   deliver glyph masks and bounded decoded pixels. Never load remote
   resources or run document code.
6. Expose document text, ranges, selection, focus, actions and change
   notifications. Offer page setup, PDF export and print submission.
   Spelling, dictionary lookup and native previews can wait.

## Order and tests

1. Restore target-specific links in a port workspace. The local ui
   package keeps only the Mac host and a Wayland stub. Compare with
   Blood source at f3fc22cb0, including pkg/ui/README.md, pkg/ui/linux,
   pkg/ui/win and docs/windows-bootstrap.md. Reconcile the patched ABI
   before copying any host. Run the object check and fake window tests
   on the Mac for each change.
2. Bring up a read-only page first. Upstream Linux has X11 and Wayland,
   wgpu on Vulkan, Fontconfig, FreeType and HarfBuzz. Its guide lists
   missing Wayland IME, horizontal scroll and screen reader support.
   ui.desktop returns Unsupported on Linux. Windows has experimental
   Win32, Direct3D 12, DirectWrite, IMM32, Unicode clipboard and UI
   Automation. Its Value provider is read-only. It needs a document
   text provider. File descriptor watches and font features return
   unsupported. Neither port supplies this app's editor mirror.
3. Prove saving and recovery on each real filesystem before enabling
   edits. Use generated notes, the byte corpus, conflicting writers,
   the four mixed seeds and 1,000 interruptions. Then test composition,
   clipboard, keyboard commands, accessibility and printed text.
4. Without a Windows PC, use an authorized hosted Windows x64 runner
   with the pinned compiler, SDK and Clang for linking, ABI tests,
   headless rendering and NTFS crash tests. Use a hosted Linux runner
   for both display protocols and native arm64 where available.
   Interactive sessions still need IME candidate placement, Narrator,
   Orca, DPI changes, printing and real display timing. No hosted job,
   VM, download or disk image was used here.

## A common glyph source, if drawing continues

Retain page.Shaper. Give the same font bytes, face index, variation
coordinates, size, features and fallback order to layout and drawing.
Handle script and direction runs, grapheme clusters, joining, ligatures,
bidi order, line breaks, vertical metrics, math tables, color emoji and
caret maps. Cache masks by face, glyph, scale and subpixel origin.
Compare bounds, advances, carets and coverage with fixed multilingual
fixtures before replacing CoreText.

Blood already has grapheme handling, page layout, math layout, the
prepared run interface and an SVG rasterizer. Its Linux host calls
HarfBuzz and FreeType. I found no complete Blood OpenType shaper and
font rasterizer in the pinned packages. Start with those libraries
behind one interface if that dependency is acceptable. A Blood-only
implementation would also need bounded font parsing, outline and
bitmap decoding, substitutions, positioning and rasterization. Use
local files or fonts licensed for redistribution. Record the version,
hash, license text, required notices and embedding rights for every
bundled face. Do not ship system fonts or SF Symbols by assumption.

## Command line export

Run this once from blood on the Mac.

```sh
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 220 -- tools/export-objects
```

The script replaces main in the app mirror for this run. It keeps the
CLI parser for export and all three output formats. It checks the target
triple in every IR file and compiles each with Clang. It checks for
definitions from markdown, page, diagram and the HTML writer, then lists
the external calls in the emitted IR. This list includes library code
retained by the compiler. A single export can use fewer calls.

On December 27 the two Linux targets each produced 115 ELF objects
with ARM64 and x86-64 entry objects respectively. Windows produced 114
objects with an AMD64 COFF entry object. Load averages were 5.51, 5.87,
5.70 at entry and 4.99, 5.69, 5.64 at exit. No target link or execution
was attempted. Ports of the adapters and a target runtime are still needed
for a working program on each platform.

The table lists the adapter calls in that run. Join each prefix to
each name in its row. Windows omitted only `blood_ui_panel_origin`.
The UI symbols are a shared ABI. The Mac supplies the implementation
used by this app, including the offscreen PNG path.

| Prefix | Names |
| --- | --- |
| `sm_` | actual advances band begin_pdf chart cwd drop_export encode_picture end_actual finish_pdf heading launch letter line local_target pdf_bytes pdf_link pdf_picture png_bytes publish_export rect sheet stage_export tick |
| `smd_` | close create flush load metadata nonce publish reader remove remove_version sync write |
| `smt_` | caret connect crossings drop font font_file glyph_boxes glyphs lines live math picture_pixels picture_size shape spans |
| `blood_ui_` | capabilities close image image_release open panel_origin present_frame read_pixels screenshot set_min_size set_visible |

The HTML writer asks HtmlImages for an encoded PNG. MacImages in
`app/native.blood` supplies it. The test in `app/html_tests.blood`
uses page.Even and an image service that declines every image.
The production path still needs CoreText, local image decoding and a
file adapter. The CLI adds 52 lines in `app/native/cli.inc` and one
include in `app/native/app.m`.
