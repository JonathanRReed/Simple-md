# SimpleMD Blood by platform

Linux and the Windows build save notes, keep private recovery journals,
watch open files and handle outside changes through the shared `store`
and `session` packages. Saving on Windows has been verified under Wine 9
on Linux; GitHub runs the Windows package on a Windows runner. Both
packages are unsigned. Unpacking them leaves desktop settings alone. You
can choose Launch at Login, Autosave and the default app in Settings. The
editor opens at 860 by 700 points unless the profile has a saved size.
Try two notes called Plan.md. The tab strip puts the different folder
first, so you can still tell the tabs apart in a narrow window.

## Mac

The Apple Silicon app uses AppKit and Core Text. The same Blood code
handles Markdown, MDX, the editor, commands, tabs, split panes and page
breaks on all three systems. A stacked divider sits on the top edge of the
lower pane's title. The desk routes editing commands to the focused field
while a panel is open.

The Mac ran the workspace check, isolated app tests, a release build
for headless checks and detached tests of the toolbar and Find fields.
The results here say nothing new about Mac saves, recovery, file watching
or crashes. See [the feature inventory](FEATURES.md) for the separate
Mac evidence. Actual input methods, VoiceOver, displays and printers need
desktop checks.

## Linux

The [Ubuntu x86-64 package](linux/APP.md) opens Markdown and MDX in Read,
Live Preview, Side by Side and Source. You can search a Git project, use
a second terminal to wait on a tab, copy rich text and paste pictures.
Settings covers appearance, typography, editor behavior, autosave, search,
spelling and printing. Saving uses atomic staging, `fsync`,
`renameat2(RENAME_EXCHANGE)` when supported (falling back to exclusive
`RENAME_NOREPLACE` or `linkat` when a filesystem refuses exchange), private
`0700`/`0600` journals with `flock`, `user.*` extended attributes, POSIX
ACLs and `inotify` file watching. Linux kernels cannot restore file birth
time (`btime`), so saves report `birth_time_lost` honestly whenever a
volume records birth times. The status icon needs a desktop that hosts GTK
tray icons. Share asks the email portal to open a draft with the clean file
attached.

GTK handles keyboard input and window focus. Pango and Cairo draw the
page. The app loads Enchant on the first spelling check, Poppler on the
first print and curl when a picture transfer starts. An explicit
`GDK_GL` setting wins. Otherwise the CPU renderer skips GL initialization.

Earlier Ubuntu 24.04.5 desktop tests ran in Xvfb and a nested
Weston session.
A separate AT-SPI client read the article and changed a selection across
an emoji. IBus committed Chinese and Japanese text. The English dictionary
supplied a correction that the editor could undo. A private portal
received one open file descriptor for the selected note. GTK printed
to its file backend. The PDF checks read the text, outline and link
destinations and compared light and dark output.

The screen reader gets a flat list. Search replacement is literal.
Launch at Login uses XDG autostart. The app asks xdg-mime to open
recognized Markdown types. It removes only its own entries from the
desktop recent list. System dictionary lookup, automatic correction and the Mac Dock menu
are unavailable. The tray, portal handoff to a mail app,
assistive devices, real monitor changes and physical printing need checks
on the intended desktop. No message went out.

## Windows paths

Keep the drive letter and use forward slashes in the app, including the
paths in recents, pins and reopened tabs. For example, `D:/Notes/Plan.md`
and `C:/Notes/Plan.md` are separate notes. Use `page.absolute(path)` to
check a path and `page.joined(folder, path)` to resolve a relative link.
The root of a drive is `D:/`. A parent step at the root stays there.

At the Windows boundary, `local_path` accepts a full path and `display_path`
uses backslashes for display and copying. A relative command argument
starts in the caller's working directory. For old entries without a drive,
`stored_path` uses the system drive only if the file exists there. Otherwise
the app drops the entry. Network shares such as `//server/share` and
drive-relative names such as `D:Plan.md` are unsupported.

In `pkg/store/save.blood`, `folder("C:/note.md")` returns `C:/` for a file
at the root of a drive, `import_image` does not double-count that slash,
and journals always record and match full drive-qualified paths so a draft
for `D:/a.md` never lands on `C:/a.md`.

## Windows under Wine

The [PC checklist](windows/CHECKLIST.md) covers the unsigned x64 ZIP.
Under Wine the app sets a per-user Run entry and registers as a choice
for Markdown files. Pick the default in the system settings. The PC checklist
includes the remaining checks for notifications, startup and the recent list.
In Wine the app opened notes through the Win32 picker, edited Unicode
text, saved notes, recovered drafts, watched files via
`ReadDirectoryChangesW`, copied and pasted, changed tabs and scrolled.
Windows has no atomic two-file exchange syscall and denies non-admin
`FlushFileBuffers` on directory handles; the Windows store returns
`Unsupported` for exchange so shared `store.save` takes its verified
`step_in` path using exclusive moves (`MOVEFILE_WRITE_THROUGH`) and atomic
hard-link publication for staging files, keeping both versions on disk if
a crash or competing writer occurs. Alternate Data Streams are copied when
supported and reported as unknown when the volume or Wine does not
implement `FindFirstStreamW`. Real Windows 10 and 11 NTFS behavior still
needs hands-on verification.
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
DPI, Explorer drops and printers. Under Wine the editor can find and replace
literal text. Online pictures use HTTPS through libcurl and Schannel.
The tests use a local server and a temporary certificate. The outline
fits at 720 points with the default text width. Choose a new name for each
export. Even `--force` cannot replace an existing file.

Two Unix tests still need separate interpretation under Wine. A program's
`wmain` sees the same character for a malformed Unix argument byte and a
literal replacement character. The command installer creates a hard link or
copies the executable if the volume cannot link it. It leaves the PATH alone. The Unix test
expects a symbolic link and shell launchers. Run `windows/check-arguments`
and `windows/check-install` alongside those tests.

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
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 6 --limit 420 -- \
  bash -ec './bloodw check && BLOOD_NO_VERDICT_CACHE=1 app/alone test -k app.'
```

The Linux compiler was Blood 0.0.23. Its x86-64 archive had SHA-256
`22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a`.
Unpack it in `$SIMPLEMD_BLOOD_ROOT/toolchain/blood-0.0.23-f3fc22cb0/bin`
with the pinned package cache under `$SIMPLEMD_BLOOD_ROOT/cache/pkgs`.
The [Linux instructions](linux/APP.md) list the development packages
and desktop checks.

For Wine add Clang 18, the POSIX x86-64 MinGW-w64 GCC and G++ packages,
Wine 9, fonts-wine, CMake and python3-fitz. Set `CURL_SRC` to a local
patched curl source directory. For the executable tested under Wine I
linked libcurl statically from Ubuntu's `curl 8.5.0-2ubuntu10.17` source
package. Blood emits the intermediate code on Linux.
The linker converts the resource, uses Blood's fallback exit hooks,
maps the stack probe and provides the CRT environment. GNU ld still
warns about MSVC directives. The package script verifies resource and
version information, checks the import list and reads the ZIP back.
No Microsoft SDK was used.

```sh
linux/package
windows/build-curl "$CURL_SRC"
windows/emit-app
windows/build
windows/package build/simplemd.exe
dir="$PWD/build/Café 夜 final"
mkdir -p "$dir"
tar -C "$dir" -xzf build/simplemd-blood-linux-x86_64.tar.gz
python3 -m zipfile -e build/SimpleMD-Blood-Wine.zip "$dir"
export SIMPLEMD_XVFB=1 WINEDEBUG=-all WINEPREFIX="$(mktemp -d)"
linux/check-services
linux/check-controls
xvfb-run -a -s '-screen 0 2200x1900x24' linux/check-find "$dir/simplemd-blood/bin/simplemd-blood"
linux/app-proofs "$dir/simplemd-blood/bin/simplemd-blood"
win="$dir/SimpleMD Blood/SimpleMD Blood.exe"
xvfb-run -a -s '-screen 0 2200x1900x24 -noreset' bash -ec '
    wineboot -i
    windows/check-services
    windows/check-controls
    windows/check-install "$1"
    windows/check-arguments "$1"
    linux/check-find "$1" --wine
    windows/check-desktop "$1"
    windows/window "$1"
    windows/check-export "$1"
    windows/check-svg "$1"
    windows/check-spell "$1"
    windows/test-provider
' bash "$win"
xvfb-run -a windows/app-proofs "$win"
```

Run the two inventories in separate build folders. Use a fresh folder
for each pass so a picture from an earlier run cannot occupy its name.
