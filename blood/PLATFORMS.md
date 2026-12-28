# What a Blood port needs

## Windows x86-64 under Wine

One large Tesser box ran Ubuntu 24.04.5, Clang 18, mingw-w64 11, GCC 13
and Wine 9 under Xvfb. I checked the [LLVM](https://llvm.org/docs/DeveloperPolicy.html),
[mingw-w64](https://www.mingw-w64.org/support/) and
[GCC runtime](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html)
terms first. I didn't install the Microsoft SDK or accept Microsoft terms.
Nothing here ran on Windows.

Blood 0.0.23 emitted the Windows runtime with the program. GNU ld rejected
the raw manifest resource and ignored the MSVC alternate names. The link
script converts the resource with windres and uses Blood's own defaults for
`blood_restore_abnormal_exit` and `blood_restore_abnormal_exit_async`.
It maps `__chkstk` to MinGW's `___chkstk_ms` and supplies `__p__environ`
from the CRT's environment. It reserves 8 MiB for the stack. GNU ld warns
about the unused MSVC directives. The probe printed `Hello from Blood`
once at load 0.38, 0.36, 0.19 on the final link.

Run from blood on the Mac. Copy the IR, resource and manifest to Linux
with the link script. The Linux packages are clang-18, gcc-mingw-w64-x86-64-posix,
g++-mingw-w64-x86-64-posix, wine64, wine, xvfb and xauth.

```sh
mkdir -p build
(cd windows/hello && ../../tools/light ../../bloodw build hello.main --target x86_64-pc-windows-msvc --emit ir -o ../../build/hello)
# Linux
windows/link build/hello /tmp/probe.exe
WINEDEBUG=-all xvfb-run -a wine /tmp/probe.exe
```

### Shared packages in Wine

On December 27, the Mac and Wine exercised the same 346 tests. Each
runner reported 347 passes. The frozen MDX test returns immediately when
`MDX_SAMPLE` is absent. Neither run had its 72 external files. The code
scanner has its own executable and counts separately.

| Package | Mac | Wine |
| --- | ---: | ---: |
| Text | 29 | 29 |
| Markdown, including five suites with 1,403 examples | 51 | 51 |
| Page, excluding the external sample | 119 | 119 |
| Diagram | 142 | 142 |
| Paint | 5 | 5 |
| Code samples | 73 | 73 |

The Mac used the native test runner. Blood only offers the target flag on
`build`, so `windows/emit-tests` turns copies of the test bodies into
functions with a main per package. It moves the host services to main,
keeps each assertion, makes a failed optional lookup an assertion failure
and runs seeds 0 through 7. Code uses the existing benchmark with its
sample checks enabled in both runs. I discarded the timings.

Run these in the Mac queue from blood. The first three test commands
reported 29, 5 and 313 passes. Run the code benchmark in a build copy of
`pkg/code` so the sample output stays there.

```sh
export BLOOD_NO_VERDICT_CACHE=1
(cd pkg/text && ../../bloodw test --engine native ./*_tests.blood)
./bloodw test --engine native pkg/markdown/bench/examples_tests.blood
app/alone test --engine native --timeout 150 pkg/{markdown,page,diagram,paint}/*_tests.blood
mkdir -p build/mac-code
rsync -a --exclude build pkg/code/ build/mac-code/
(cd build/mac-code && mkdir -p build && ../../bloodw build codebench.main --release --opt 3 -o build/bench && samples=(samples/*) && build/bench "${samples[@]##*/}")
windows/emit-tests
```

Copy `build/windows-tests` and the Windows scripts to Linux. Keep the
checkout layout for `pkg/text`, `../app/test/fixtures/bytes`,
`pkg/markdown/examples`, `pkg/page/examples` and `pkg/code/samples`.
Run `xvfb-run -a windows/test-wine` from blood. The final Wine run
started at load 0.38, 0.36, 0.19 and ended at 1.24, 0.61, 0.28.
The Mac run started at 15.69, 18.63, 17.24 and ended at 19.14, 20.47,
18.28. One run per host with the final scripts. The Mac also built and
rendered the comparison pages during the package run.

### The app in Wine

**Copy edits before closing.** The trial edits notes in memory. It opens
local files on the current drive, checks the handle and verifies the
identity again after reading. The note store cannot publish a file.
Export has a separate writer that requires a new name, even with
`--force`. I tested the x64 executable under Wine 9 on Ubuntu 24.04.5.
I haven't run this build on a Windows PC.

Blood 0.0.23 emits the exported painter when the app declares its Windows
C sources. I checked that with a tiny export, then built `app.main`.
`windows/emit-app` now verifies the definition of `sm_paint`. It leaves
the source alone and does no extra drawing at startup.

Run the compiler in the Mac queue. Copy the resulting IR directory to the
same location in the Linux checkout. Add python3-pil and fonts-dejavu-core
to the packages above. The proof scripts also use xdotool, xclip,
poppler-utils, time, ImageMagick, Vim, Git and OpenSSL.
The 5,020,112-byte ZIP contains a 12,763,638-byte x64 program,
a generated note, licenses and a
[one-page checklist](windows/CHECKLIST.md). I checked its resource table,
manifest, version, imports and extracted bytes. It includes no fonts,
installer or extra DLLs. I neither signed nor published the ZIP.
The host has 3,588 lines under `app/windows` and uses 53 more under
`app/shared`. The executable imports system DLLs only. Windows 10 and
11 still need separate checks for missing components.

```sh
# Mac, from blood
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 6 --limit 420 -- windows/emit-app
# Ubuntu, from blood
windows/build
windows/package build/simplemd.exe
python3 -m zipfile -e build/SimpleMD-Blood-Wine.zip build/unpacked
export WINEPREFIX="$(mktemp -d)" SIMPLEMD_XVFB=1 WINEDEBUG=-all
exe="build/unpacked/SimpleMD Blood/SimpleMD Blood.exe"
xvfb-run -a -s '-screen 0 2200x1900x24 -noreset' bash -ec '
    wineboot -i
    /usr/bin/python3 windows/measure "$1"
    /usr/bin/python3 windows/check-desktop "$1"
    /usr/bin/python3 windows/window "$1"
    /usr/bin/python3 windows/headless "$1" build/wine-pages
    /usr/bin/python3 windows/check-export "$1"
    windows/test-provider
' bash "$exe"
windows/app-proofs --list
xvfb-run -a windows/app-proofs "$exe" >build/summary 2>&1 || tail build/summary
windows/results build/summary
```

### What the Wine checks cover

The extracted app launched without arguments. Ctrl+O opened a generated
note through the Win32 picker. At 1x and 2x the window took keyboard
and mouse input, switched tabs, pasted Unicode, scrolled, changed theme
and refused to save. The proof reads GDI row counts and frame checksums.
The light and dark 1800 by 1640 pages came from headless rendering.
Both matched the corresponding pages before the performance change,
byte for byte. The Mac renders a narrower column and smaller letters.

The Win32 host looks for Sitka Text or Constantia for prose, Segoe UI
Variable or Segoe UI for controls, and Cascadia Mono or Consolas for code.
Wine used fallback fonts. DirectWrite measures glyph clusters and reports
caret positions when available. Wine 9 leaves some hit tests unimplemented.
The fallback maps cluster widths to UTF-8 byte positions.

Wine exercised folder navigation, bounded project searches, diagrams,
image imports, undo, and local PNG rendering. The decoder accepts PNG,
JPEG and the first GIF frame. It refuses files above 25 MiB and images
above 32 million pixels. It never hands markup or a URL to a decoder.
The HTML writer re-encodes local pixels. PDF uses the shared pagination,
rasterized pages and a searchable text layer with word positions. The export check reads the PDF back,
renders it independently and checks the source and existing outputs
after attempted replacements. The print dialog uses the same sheets.
I didn't send anything to a printer.

A separate Wine program exercised the actual text provider with a
recording editor callback. It checked an emoji selection, range search,
a stale selection and a focused action. It sent synthetic drop and DPI
messages, tested a short bitmap and round-tripped HTML and PNG through
the private clipboard. These checks cannot tell us how Narrator, Explorer
or a physical display behaves. Japanese and Chinese input use IMM32.
The spelling adapter asks for the system service. Both need a real PC.

### App proof results under Wine

The unpacked program passed 129 of 150 scripts in `windows/app-proofs`.
I sent alternate names to two private Wine prefixes. Each
copy had SHA-256
`0cdc884fbe6e04dfed5e365ecd58dd596ee63f9b519672c9dd8ce7ab610bb840`.
The run started at load 0.67, 1.08, 0.98 and ended at 2.98, 2.28, 1.51.
The separate `night_pictures` script failed its narrow rail check at 720
points on both Wine builds. The 900-point contrast checks passed.

| What failed under Wine | Scripts |
| --- | --- |
| SVG images | `daily_gallery`, `daily_image_edit`, `daily_public_images`, `reader_keys` |
| Git filters, system search and home abbreviation | `daily_index`, `daily_scope`, `night_quick` |
| Argument encoding, Windows path rules and waiting for another process | `cli`, `cli_export`, `note_routes`, `callers` |
| The proof expects replacement advice or a simulated Mac print job | `export_details`, `output_job` |
| The proof counts PDF images to detect pictures, but every sheet is an image | `daily_unsaved`, `daily_web`, `inert_documents` |
| Mac menu rows and unavailable spelling suggestions | `night_desktop`, `night_spelling` |
| Live frame differences, wrapping and the Mac scroll transcript | `live_numbers`, `type_roles`, `run` |

The separate Wine race check left a competing writer's output intact.
`daily_pagination` passed with tall and wide pictures, code and tables on
Letter and A4. `output_words` passed in both themes, including the nine-page
text comparison. I ran eight rounds of the workspace check, app check and
native app tests in the Mac queue. The last round passed 124 app tests.
I removed the rented Linux machine after collecting the ZIP and pictures.

### CPU measurements in Wine

One four-core Tesser machine ran `windows/measure` under Wine 9 and Xvfb.
It used a new profile for each launch and a generated 2,482-byte note.
The Wine prefix was warm. Load started at 1.38, 1.26, 1.03 and ended
at 0.98, 1.17, 1.00. Each scale had three starts and 30 samples per
input. Startup ends at the first submitted frame. Input timing runs
from Win32 event dispatch to completion of the next GDI copy. These
figures exclude display latency. RSS covers the Linux process running
the executable after scrolling, typing and copying.

| Scale | Start in ms | Typing median / p95 in ms | Wheel median / p95 in ms | RSS in MiB |
| --- | --- | --- | --- | --- |
| 1x | 95.2, 114.0, 95.2 | 1.09 / 1.82 | 1.23 / 2.81 | 65.0, 61.2, 65.2 |
| 2x | 99.6, 99.3, 99.2 | 3.12 / 3.46 | 3.71 / 6.86 | 101.4, 101.9, 101.5 |

A first run reached 2,323 MiB at 2x. Reusing one DirectWrite target
of the same size stopped the per-frame growth in the repeat. This short
Wine run gave no reason to add Direct3D or DirectComposition. It says
nothing about sustained use on a PC.

## Linux x86-64

The [full app](linux/APP.md) runs on X11 and Wayland. You can read
and edit Markdown and MDX, search Git projects, copy rich text, paste
pictures and export HTML, PDF or PNG. **Copy your edits before closing.**
The Linux app can't save notes or recover them. It can write new image
attachments, preferences and requested exports.

Both desktops use the same Blood code for editing and layout. GTK 3
delivers input and draws the CPU buffer. Pango shapes the lines for the
window and PDF. Cairo writes the PDF and Poppler sends it to the GTK
print dialog. The Linux package targets Ubuntu 24.04 on x86-64.
Run `./linux/package` from this folder to build it.

I used Xvfb for X11 and Weston for Wayland. A separate AT-SPI client
read the article, changed a selection across an emoji and activated a
picker row. The IBus tests committed Japanese and Chinese and undid
each change. I printed a generated note to PDF through the GTK dialog
and read the words back. I haven't used a physical printer or display.
The earlier reader and Windows observations below describe their
respective builds.

## Earlier Linux reader experiment

A small Linux reader draws a fixed Markdown note and scrolls it in an X11
window. The full app failed to link in that run. See the separate Wine results above.

On December 27, 2026 I ran the code in `990f637b` on one large Tesser
machine with Ubuntu 24.04.5, four x86-64 CPUs, 16 GB and Clang 18.
The shared packages and Mac build inputs match `530a60d3`. The Mac
workspace check passed. I didn't compare Mac binaries.

### What ran

| Area | Passed | Failed | Couldn't run | What the result covers |
| --- | ---: | ---: | ---: | --- |
| Text | 29 | 0 | 0 | Includes the old app's byte fixtures. Run from `pkg/text` so the relative path resolves. |
| Markdown | 51 | 0 | 0 | 46 package tests and five suites with 1,403 examples in `bench/examples_tests.blood`. |
| Page | 119 | 0 | 1 | Blood reports 120 passes. The frozen MDX sample returns immediately without `MDX_SAMPLE`. Its 72 external files were absent. The checked-in geometry examples ran. |
| Diagram | 142 | 0 | 0 | All the package test files. |
| Paint | 5 | 0 | 0 | CPU drawing, including masks, clipping and pictures. |
| App | 95 | 0 | 4 | Live layout after edits, MDX edits and spelling undo link to `store.Mac`. The link deadline test needs `sm_local_target` and `sm_project`. |
| Code | 73 samples | 0 | No test declarations | The benchmark executable ran its examples, allocation checks and 13,700 trials per sample. The separate Shiki comparison and external corpus need data outside this checkout. |

Of 446 test declarations, 441 exercised their cases. The runner counted
442 passes and refused to link four. The 73 code samples count separately.
An initial filter for `text.` also picked up Mac font and UI tests.
The final run selected files. No test or shared code needed a change.

For the full app, `./app/alone build app.main -o simplemd` reported
187 distinct unresolved names. I counted 126 `sm_` calls, 25 `blood_ui_`,
19 `smt_` and 17 `smd_`, including test hooks. This was one link attempt,
with load averages of 0.15, 0.58, 0.32 at entry and 0.85, 0.70, 0.36 at exit.

### What the pictures prove

`linux/reader.blood` opens the sample with `text.Document` and parses it with
`markdown.parse`. The app's `page.Page` lays out the note.
Pango shapes each run with HarfBuzz and FreeType. Cairo draws the glyphs
on a transparent layer. `paint.draw` draws the paper, quote rule and
scrollbar and blends the glyphs into the result. Cairo writes that buffer
to PNG, or Xlib presents it to Xvfb. The proof uses no GPU.

In light and dark mode, the proof compares all 1280 by 832 RGB pixels at
2x. It reads the window itself, sends two wheel clicks down, then two up.
Both positions and the return to the top match separate headless renders.
Text in both views moves up 352 pixels. On the first run the scrollbar
changed size because the page still estimated the last blocks. The
reader now measures this short note before the first frame.

This only covers a fixed window and the Latin text in the example.
There is no file picker, arbitrary file input, editing, selection, formula
layout, picture decoding or icon drawing. The unused shaper methods in
this proof return empty results. I didn't run Wayland, a physical display
or the upstream GPU backend.

`wc -l linux/*` gives 462 lines. The reader takes 124 Blood and 197 C
lines. Its manifest and build script take 35. Tests and proofs take 106.
The local run report in `build/REPORT.md` links to eight pictures and
lists the unresolved names and checksums. These generated files stay in
the worktree.

### Repeating the run

I downloaded [Blood 0.0.23](https://github.com/anomalyco/blood/releases/tag/v0.0.23)
on Linux and checked `blood-0.0.23-linux-x86_64.tar.gz` against the
release's `SHA256SUMS.txt` with `sha256sum -c`. The SHA-256 was
`22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a`.
I unpacked the archive directly into
`$SIMPLEMD_BLOOD_ROOT/toolchain/blood-0.0.23-f3fc22cb0/bin`.
Only the rented machine held the Linux compiler. I copied the pinned
package directories and their workspace, Git and tag receipts from the
project's existing `cache/pkgs`. Keep the cache writable only by its owner.
I verified the returned files before removing the machine.

Use Ubuntu's Clang, rsync, util-linux, libpango1.0-dev, libcairo2-dev,
libharfbuzz-dev, libfreetype-dev, libx11-dev, fonts-dejavu-core and
fonts-dejavu-extra. The window comparison also needs xvfb, xauth,
xdotool, python3-pil and python3-xlib. Run from `blood` with the project
root above set to an absolute path.

```sh
./linux/proof
./linux/tests
```

The proof builds in `build/linux`. Run `./reader` there for `note.png`,
or `./reader --window` on 24-bit X11. Use the wheel to scroll and Escape
to close. Add `--dark` for the other theme.
The final proof ran once after the last edit. Load went from
1.50, 0.85, 0.44 to 2.11, 1.00, 0.49.

The test script uses a Linux copy of `bloodw` with `flock` in place of
the Mac queue and lock. It enables the benchmark's sample loop in a copy
and discards timings. It exits nonzero on the four app link errors.
One complete run with verdict caching off started at 0.47, 0.63, 0.35
and ended at 2.27, 1.10, 0.54. The two runs overlapped.

### What we can keep

I compared the missing UI names with the C definitions in Blood
`f3fc22cb0`, under `pkg/ui/linux` and `pkg/ui/win`. Both have 18 of the
25 names, including open, poll, present, image upload and readback.
A matching name says nothing about supported modes. For example,
`blood_ui_panel_origin` only knows X11 on Linux. The Linux GPU path needs
wgpu-native and Vulkan. The Windows path uses Direct3D 12.

Keep our Blood routing, document state and command IDs. Restore the
target link sections, headers and native files from that pin in a port
workspace. The local `pkg/ui/package.blood` links only the Mac.
[Our UI patches](pkg/ui/PATCHES.md) rule out a straight replacement.

* Neither host implements the seven `blood_ui_editor_` calls for `activate`,
  `attach`, `boundary`, `line`, `notify`, `read` and `splice`. Both need a versioned
  editor mirror, marked text, selection and the callback into Blood.
* Our face 255 carries a prepared paragraph and line number. The Metal
  callback consumes it. Give each backend the same glyphs and positions,
  or present CPU pixels. Ordinary text runs cannot decode these handles.
* Keep the shared image lifetimes across document windows, click counts
  and added accessibility roles. Replace AppKit's shared event wait,
  Metal caches and SF Symbols. Upstream `ui.desktop` is a separate package.

### Estimates made before the full Linux port

Each range estimates lines of code to add or change. It excludes copied
upstream code, generated files and tests. I assumed we would reuse each
host and system libraries. I used the Mac code for scale. For example,
`shape.m` has 603 lines, `picture.m` 139, `paper.inc` 338 and `files.c` 337.
The ranges overlap where one adapter serves several features.
The Windows estimates below start with the Wine build.

| Area | Linux | Windows |
| --- | --- | --- |
| Window | The proof uses Xlib. Upstream has XCB and Wayland. Connect the app loop, resize, scale, tabs, wakeups, drop events and settings windows. 1,200 to 2,200. | Check monitor transitions, title colors and contrast on real displays. Finish tab overflow, preference panels and multiwindow focus. 400 to 800. |
| Input and input methods | The proof takes the wheel and Escape. Upstream has xkbcommon. The optional Wayland text-input-v3 headers are absent and `ti_delete_surrounding` does nothing. Add horizontal scroll, X11 composition and the editor bridge. 900 to 1,600. | Try the IMM32 bridge with real CJK keyboards. Add TSF text services, clause placement and reconversion. 400 to 850. |
| Menus and shortcuts | Reuse command IDs and upstream Ctrl mapping. Replace Mac key codes, build menus, recent items and command state. 450 to 850. | Add recent files, context menus, shortcut labels, keyboard layouts and disabled commands. 250 to 500. |
| File dialogs | `ui.desktop` returns Unsupported. Add portal open, save, folder and confirmation flows. 250 to 500. | Add multi-drive and folder selection. Verify cancellation and long paths. 120 to 260. |
| Clipboard | X11 and Wayland text selections exist. Add HTML, local files, PNG and editor paste. 350 to 700. | Test formatted paste in other applications and add more bitmap formats. 100 to 250. |
| Fonts | Pango works for the sample. Upstream also has Fontconfig, HarfBuzz and FreeType. Finish caret maps, bidi spans, breaks, tabs, fallback, math and prepared lines. 650 to 1,200. | Finish bidi selection, word breaks, fallback, typography, inline boxes and math. 550 to 1,000. |
| Pictures | Upstream uploads pixels. Add bounded local decoding, orientation, color conversion, chart labels and cache release. 350 to 700. | Add orientation, safe SVG, WebP, AVIF and color management. Check reparse points and aliases on NTFS. 350 to 750. |
| Spelling | Blood picks prose ranges. Replace NSSpellChecker with an Enchant adapter, suggestions, ignored words and revision checks. 180 to 350. | Verify installed languages and suggestions. Connect asynchronous corrections and revision checks. 150 to 320. |
| Accessibility | `page.voices` supplies roles. The upstream AT-SPI capability is off. Register the tree and expose text, focus, selection, actions and change signals. 1,000 to 2,000. | Add a navigable child tree, text-change notifications, scrolling and richer selection geometry. Verify COM lifetime with Narrator. 500 to 1,000. |
| Printing and PDF | Reuse pagination. Replace Core Graphics and PDFKit with PDF output, embedded text, links, page setup and print submission. 500 to 1,000. | Add vector text, outline entries and links. Verify print cancellation and pagination on real drivers. 450 to 900. |
| File watching | Upstream can watch a descriptor. Add inotify directory watches, move pairing, replacement, overflow recovery and app dispatch. 250 to 500. | The upstream descriptor watch returns zero. Add ReadDirectoryChangesW, cancellation, overflow recovery and app dispatch. 300 to 600. |
| Saving | Shared disk contract only. The table below covers the missing native calls and weaker guarantees. 450 to 900. | Only local reads ran. Add reparse point policy, sharing, ACLs, replacement, flushing and recovery. 700 to 1,300. |
| Packaging | Only the proof builds. Add native links, dependency checks, a desktop entry, MIME registration, icons and installation. 200 to 450. | Test the unsigned ZIP on Windows 10 and 11. Optional installation and association UI would add 150 to 350. |

The Wine trial searches local project names and follows local links.
Git ignore rules, system-wide indexing, editor Find and Replace, full
regular expressions and cross-process command-line waits need another
700 to 1,400 lines. These estimates overlap. I haven't tested a Windows
PC, a GPU, an installer or a live screen reader.

### Mac disk calls and Linux counterparts

I read [the disk adapter](pkg/store/native/files.c) without changing or
running it. The Linux column lists candidates and gaps.

| Mac call or field | Linux counterpart and limit |
| --- | --- |
| `stat`, `lstat`, `fstat`, `fstatat` with `st_mtimespec`, `st_ctimespec`, `st_birthtimespec` | Use `st_mtim`, `st_ctim` and `statx` with `STATX_BTIME` when the returned mask includes it. |
| `st_flags`, `UF_IMMUTABLE`, `SF_IMMUTABLE` | Check `STATX_ATTR_IMMUTABLE` and the support mask or `FS_IOC_GETFLAGS` where available. |
| `fcntl(F_GETPATH)` | `readlink` on `/proc/self/fd/N` if mounted. Recheck identity and link count. The Mac wrapper allocates 1,024 bytes, shorter than Linux PATH_MAX. |
| `statfs`, `fsgetpath` with volume ID and inode | `fstat` on a retained descriptor can check links. Linux has no general unprivileged inode-to-path lookup. Keep the uncertain result. |
| `open` with `O_EXLOCK` and `O_NONBLOCK` | `open` then `flock(LOCK_EX \| LOCK_NB)` leaves a gap. Exclusive creation uses `O_CREAT \| O_EXCL`. |
| `arc4random_buf` | Same on this glibc or a complete `getrandom` read. |
| `acl_get_fd`, `acl_init`, `acl_set_fd`, `acl_free` | libacl has POSIX access ACLs. A mode-derived private ACL replaces the empty Darwin ACL. Deny entries have no direct mapping. |
| `flistxattr`, `fgetxattr`, `fsetxattr` | Linux uses shorter signatures and namespaced keys. Report unsupported names and restricted attributes. |
| `fsetattrlist(ATTR_CMN_CRTIME)` | No general Linux birth-time setter. Report the metadata loss. |
| `getattrlist(ATTR_VOL_CAPABILITIES)` and `statfs.f_mntonname` | No matching capability query. Handle unsupported flags on the target filesystem. |
| `renamex_np`, `renameatx_np` with `RENAME_EXCL` or `RENAME_SWAP` | `renameat2` with `RENAME_NOREPLACE` or `RENAME_EXCHANGE` where supported. Ordinary rename can overwrite a competing file. |
| `fcntl(F_FULLFSYNC)`, directory `fsync` | File `fsync` and directory `fsync`. Durability depends on the filesystem and device. |
| `readdir` with `d_namlen` | Measure the NUL-terminated `d_name` with `strlen`. |

## Earlier cross-compilation on the Mac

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
That study stopped at object files on both platforms.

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
   Orca, DPI changes, printing and real display timing. The earlier object study used no hosted job,
   VM, download or disk image.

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

## Earlier command line export study

Run this once from blood on the Mac.

```sh
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 220 -- tools/export-objects
```

The script replaces main in the app mirror for this run. It keeps the
CLI parser for export and all three output formats. After checking the
target triple in every IR file, the script compiles each with Clang.
It checks for definitions from markdown, page, diagram and the HTML writer, then lists
the external calls in the emitted IR. This list includes library code
retained by the compiler. A single export can use fewer calls.

On December 27 the two Linux targets each produced 115 ELF objects
with ARM64 and x86-64 entry objects respectively. Windows produced 114
objects with an AMD64 COFF entry object. Load averages were 5.51, 5.87,
5.70 at entry and 4.99, 5.69, 5.64 at exit. No target link or execution
was attempted. That export path still needs native adapters and a link
on each platform.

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
`app/native.blood` supplies it. In `app/html_tests.blood`, page.Even
and an image service that declines every image stand in for the native
services. Production still needs CoreText, local image decoding and a
file adapter. The CLI adds 52 lines in `app/native/cli.inc` and one
include in `app/native/app.m`.
