# SimpleMD Blood by platform

**Copy edits before closing on Linux or Windows.** Both builds keep note
edits in memory. Neither can save a note, recover a draft or watch a file.
An image attachment, an export and changes to the preferences can write
files. Undoing an image insertion leaves the attachment on disk.

The Windows build has run **only under Wine 9 on Linux**. Both packages
are unsigned. Neither installs the app, registers file types or changes a
desktop default.

## Mac

The Apple Silicon app uses AppKit and Core Text. The same Blood code
handles Markdown, MDX, the editor, commands, tabs, split panes and page
breaks on all three systems. A stacked divider sits on the top edge of the
lower pane's title. The desk routes editing commands to the focused field
while a panel is open.

For this port update the Mac ran the workspace check, the isolated app
check and the native app tests. Each completed round passed 126 app tests.
The Mac did not run a window, a release build or the package comparisons.
The results here say nothing new about Mac saves, recovery, file watching
or crashes. See [the feature inventory](FEATURES.md) for the separate
Mac evidence. Actual input methods, VoiceOver, displays and printers need
desktop checks.

## Linux

The [Ubuntu x86-64 package](linux/APP.md) opens Markdown and MDX in Read,
Live Preview, Side by Side and Source. You can search a Git project, use
a second terminal to wait on a tab, copy rich text and paste pictures.
Settings covers appearance, typography, editor behavior, search, spelling
and printing. Autosave stays disabled. The status icon needs a desktop
that hosts GTK tray icons. Share asks the email portal to open a draft
with the clean file attached.

GTK handles keyboard input and window focus. Pango and Cairo draw the
page. The app loads Enchant on the first spelling check, Poppler on the
first print and curl when a picture transfer starts. An explicit
`GDK_GL` setting wins. Otherwise the CPU renderer skips GL initialization.

On Ubuntu 24.04.5 the extracted program passed all 151 headless scripts
and five additional checks. Desktop tests ran in Xvfb and a nested
Weston session.
A separate AT-SPI client read the article and changed a selection across
an emoji. IBus committed Chinese and Japanese text. The English dictionary
supplied a correction that the editor could undo. A private portal
received one open file descriptor for the selected note. GTK printed
to its file backend. The PDF checks read the text, outline and link
destinations and compared light and dark output.

The screen reader gets a flat list. Search replacement is literal.
The app has no system dictionary lookup, automatic correction, login
registration or Mac Dock menu. The tray, portal handoff to a mail app,
assistive devices, real monitor changes and physical printing need checks
on the intended desktop. No message went out.

## Windows under Wine

The [PC checklist](windows/CHECKLIST.md) covers the unsigned x64 ZIP.
The extracted program passed 147 of the 150 scripts from the earlier
Wine report. Including the Linux command installer and four extra
checks, it passed 151 of 155. The failing scripts were `cli`,
`daily_web`, `output_job` and `install_command`.
In Wine the app opened notes through the Win32 picker, edited Unicode
text, copied and pasted, changed tabs, scrolled and refused to save.
A second terminal waited for the original tab. Interrupting a caller
left the other waits intact. The app can show private recent-file labels
and search a bounded part of a project.

The shared picture bank holds up to 128 MiB. Windows decodes local PNG,
JPEG and the first GIF frame. The SVG reader accepts a root with integer
dimensions, filled rectangles and stroked paths using uppercase M, L,
Q and T. It rejects other markup, references and scripts. It sends only
drawing commands to the diagram painter. The checks exercised the wave
fixture and rejected a script, a nested image, a URL fill, an oversize
canvas and a path over the command limit.

DirectWrite supplies the glyph outlines for PDF text. Internal and
external links have separate PDF annotations. Page numbers, repeated
headers, word order, tall and wide pictures and breaks on A4 and Letter
were checked with independent PDF readers. The print dialog uses the
same page breaks and can select a page range. The offscreen print test
decoded prepared sheets. No Windows print job ran.

The editor exposes UTF-16 text ranges to UI Automation and accepts
composition through IMM32 and a TSF text store. A separate Wine program
called those providers with a recording editor. It checked selection,
surrogate boundaries, geometry, a stale range and composition state.
The spelling proof used a disposable UTF-8 word list. It did not test
the Windows spelling service.

Windows 10 and 11 still need hands-on tests for real input methods and
candidate placement, Narrator, spelling, fonts, high contrast, per-monitor
DPI, Explorer drops and printers. The Windows app lacks online picture
loading, the Linux command installer, full editor Find and Replace and
a complete accessibility tree. Wine converts malformed Unix arguments to
Unicode before the application sees them.
The separate `night_pictures` check failed at 720 points under Wine.
At that width the fallback font left too little space for the outline
rail. The same window passed with a 46-character reading column. Choose a new name for each export. Even `--force` cannot
replace a Windows file.

## Shared limits

Both ports use the same code in [app/shared](app/shared) for picture
storage, image budgets, page coordinates, progress deadlines, reader
labels and project filters. The host still opens and verifies files,
shapes text, draws glyphs and calls the desktop services.

Linux asks Git for tracked and untracked names when it can. The fallback
walk on both ports reads nested ignore files, including negations and
directory rules, and tracked names in version 2 or 3 Git indexes. The
walk stops at 20,000 entries or six levels and skips hidden directories
and links. Some Git patterns, global exclude files, worktree layouts
and index versions are outside that fallback.

## Repeating the checks

Run these commands from the Blood directory with the project's pinned
compiler and package cache. Use generated documents and disposable
profiles. The Mac checks run as one job in the project queue.

```sh
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 5 --limit 420 -- \
  bash -ec './bloodw check && app/alone check app && BLOOD_NO_VERDICT_CACHE=1 app/alone test --engine native app/*_tests.blood'
```

The Linux compiler was Blood 0.0.23. Its x86-64 archive had SHA-256
`22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a`.
Unpack it in `$SIMPLEMD_BLOOD_ROOT/toolchain/blood-0.0.23-f3fc22cb0/bin`
with the pinned package cache under `$SIMPLEMD_BLOOD_ROOT/cache/pkgs`.
The [Linux instructions](linux/APP.md) list the development packages
and desktop checks.

For Wine add Clang 18, the POSIX x86-64 MinGW-w64 GCC and G++ packages,
Wine 9, fonts-wine and python3-fitz. The build emits Windows IR on Linux.
The linker converts the resource, uses Blood's fallback exit hooks,
maps the stack probe and provides the CRT environment. GNU ld still
warns about MSVC directives. The package script verifies resource and
version information, checks the import list and reads the ZIP back.
No Microsoft SDK was used.

```sh
linux/package
windows/emit-app
windows/build
windows/package build/simplemd.exe
dir="$PWD/build/Café 夜 final"
mkdir -p "$dir"
tar -C "$dir" -xzf build/simplemd-blood-linux-x86_64.tar.gz
python3 -m zipfile -e build/SimpleMD-Blood-Wine.zip "$dir"
export SIMPLEMD_XVFB=1 WINEDEBUG=-all WINEPREFIX="$(mktemp -d)"
linux/app-proofs "$dir/simplemd-blood/bin/simplemd-blood"
win="$dir/SimpleMD Blood/SimpleMD Blood.exe"
xvfb-run -a -s '-screen 0 2200x1900x24 -noreset' bash -ec '
    wineboot -i
    windows/check-desktop "$1"
    windows/window "$1"
    windows/check-export "$1"
    windows/check-svg "$1"
    windows/check-spell "$1"
    windows/test-provider
' bash "$win"
xvfb-run -a windows/app-proofs "$win"
```

The [local report](build/REPORT.md) records the checks by name, the
failures, timings, package hashes and 2x pictures for this worktree.
