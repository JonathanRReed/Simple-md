# SimpleMD app

This directory contains the Electron app. Bun bundles the TypeScript code; Rust provides `simplemd-helper` for file exchange and macOS save metadata.

## Read and edit

Open a Markdown file through File > Open, a file association, or the command line. Switch between Live Preview, Side by side, and Source editing in the View menu or command palette. Live Preview switches to source editing above 250,000 characters.

Wide tables in Read, the Side by side preview, and Live scroll inside the table. Tab to the table's scroll region and use the arrow keys. Tab to the Copy button above a code block to copy its code. Read and Side by side show which images are missing or blocked, along with their alt text. If math or a diagram fails to render, Tab to its Copy Source button to copy the source.

The renderer supports Shiki code highlighting, KaTeX math, Mermaid-compatible diagrams through Pele, task lists, footnotes, GitHub alerts, and frontmatter. Bare links preserve encoded equals in query strings. Equations containing escaped dollar signs preserve paired emphasis characters. Author HTML is sanitized. Markdown and MDX are editable. JSX components and expressions never execute.

Settings opens from the toolbar, app menu, or Command/Control+,. It controls appearance, editing defaults, text size, autosave, Vim, spellcheck, and login behavior. Changes apply immediately and persist. If the config watch fails, SimpleMD checks for external edits while it restores the watch. Old preview and shortcut settings are ignored on load and removed on the next save.

In Read and Split preview, Edit > Copy As copies the exact selected range and its formatting with Copy Formatted or Copy as HTML. Copy as Markdown uses the source blocks that the selection touches.

Read Find resumes where you left off when you reopen the same query. By default it searches for literal text without matching case. Tab to Match case or Use regular expression to toggle those options. Regex Find applies one deadline to preparing the document, matching, and creating highlights. The Find bar explains when a search exceeds its time or size limit. The app includes find and replace, outline navigation, section folding, Vim mode, spellcheck, table editing, theme and reading-width settings, PDF export, HTML export, and printing. Pasted images up to 25 MiB are copied to an `assets/` folder beside the document unless `image-folder` says otherwise. The editor accepts up to 64 MiB of UTF-8 document text. Local Markdown links open in the app, with back and forward navigation. Opening a file through a symlink keeps its alias name and path. Opening the same file through another path focuses its existing tab. Reopen Closed Tab and opening a recently closed file in the same window restore the reading position from memory. An explicit line or heading takes priority. A symlinked note uses the target’s Markdown or MDX format and resolves local links and media from the target’s folder. A sibling opened from a symlinked folder keeps that folder spelling when it points to the same file. CLI export uses the same rules. Link opens and HTML export check the current project folders before accessing local files. Following a heading link reveals any enclosing disclosure. Hover or focus a link to see its destination in the pane footer. Local destinations appear relative to the document. A keyboard jump puts focus on the destination. Tab and mode controls show where keyboard focus moves. Returning from the editor to Read puts a focus ring around the reading pane. Editable tasks can be toggled from Read, including in untitled notes. Tab to a heading's Copy Heading Link button, use the heading's context menu, or press Command/Control+Shift+C on an outline result. In a Git repository the heading context menu also offers a repository-relative link.

In Read and Split, Tab to a loaded image and press Enter to view it, or choose View Image in its context menu. For a linked image, Enter follows the link and Alt+Enter opens the viewer. Actual size shows the image at its original dimensions. Escape returns to the same focus and scroll position. For a rendered table, choose Copy Table as TSV in its context menu or focus the table and press Command/Control+Shift+C. Tabs and line breaks within a cell become spaces. Spanned rows and columns get empty fields so cells stay aligned in a spreadsheet. Tall tables keep their headings visible while you scroll inside them. Tab to the table and use the arrow or Page Up and Page Down keys. Hover or focus a footnote reference to preview its text. Press Escape to dismiss the preview, or activate the reference to jump to the note.

Use File > Lock for Review to protect the current saved tab from edits. Save or undo pending changes first. Click Unlock in the banner or choose File > Unlock Tab to edit again. The tab still shows changes from disk. Opening the same file in SimpleMD or through the CLI focuses the existing tab and honors a line or heading request in its current view. Closing the tab clears the lock. Click a task checkbox, or focus it with Tab and press Space, to toggle the task. External file changes require Reload or Keep mine when they conflict with local edits. A tab marks its watch highlights seen when you return after leaving them visible in the focused window for at least one continuous second. The reading view keeps the passage at the top in place when it can match the same content, even if another program moves that passage to a different line.

Use Edit > Check Local Links to check file and image targets and heading fragments in the current document. Choose a result to jump to its source line. The check works offline and reports when it could only check part of the document.

After an external rewrite, changed words are underlined in Read and the editor. Hover over a deletion mark or Tab to it to read the removed text. A screen reader reads the text when the mark receives focus. Press Escape to dismiss it. Broad changes use a gutter mark. Use Next Change or Previous Change to move between changes, and Mark Seen to clear them.

Saves preserve UTF-8 bytes, the BOM, existing line endings and the final newline. New line breaks use the original file's dominant ending, or LF on a tie. Invalid UTF-8 and files containing NUL bytes, including UTF-16, open read-only. A clean read-only file can close without a save prompt, even if decoding expands it beyond the editing limit. Table navigation leaves spacing intact, and task toggles change only the checkbox marker.

A clean open note that changes to invalid UTF-8 reloads read-only. If you have unsaved edits, the app offers to reload or save a copy.

A save atomically replaces the file. Other hard links keep the old content. Saving through a symbolic link replaces its target and keeps the link. On macOS, the Rust helper copies extended attributes, Finder tags and ACLs to the temporary file before replacement. The app restores permissions separately and does not copy BSD flags. Metadata copy and exchange share one short-lived process per save, with a five-second timeout. A metadata-copy failure logs an error and the save proceeds. A quiet notice warns once per document per session that tags or extended attributes could not be preserved. Build the helper with `bun run build:native` to preserve metadata during development. Temporary and recovery files beside a document use the start of its name when the full name would be too long, so a document with the longest name its volume allows still saves. A new file is never created by replacing one: on a volume without an exclusive rename the app uses a hard link, and without either operation it asks you to choose a different destination.

On macOS and Linux volumes that support atomic exchange, saves check the displaced bytes and restore a conflicting version; if another replacement races with rollback, the conflict notice names a sibling file containing the other version. Windows and volumes without exchange still compare before renaming, so a replacement in that gap can be overwritten. An in-place truncate-and-write that pauses long enough to pass the read-stability checks can still look complete.

Locked or unwritable files open read-only. Document reads use a nonblocking file handle, require a regular file and stop at 64 MB. This leaves room above the 20 MB rendering gate while rejecting FIFOs, devices and directories.

Local resources and links stay within the detected Git or Astro public root, or the document folder when no root exists. A leading slash without a project root resolves inside the document folder. Relative images also resolve when the document sits directly in a filesystem root. Desktop previews and printing require local images to be regular files within the issuing document's resolved roots. Untitled documents can show local images after saving. HTML export embeds supported local images up to 25 MiB each and 64 MiB total in unique local image bytes, after checking their real paths and file types. A 128 MiB encoded-image limit also applies to repeated occurrences. A missing, unsupported or refused image logs a warning and does not cancel export. HTML export uses a light palette, keeps your reading typography, and embeds supported local picture and responsive-image candidates. Missing images are labeled when no usable candidate remains. Local links are removed so an export can be shared without disclosing disk paths. Remote images and video load over the network when enabled. Set `remote-images = false` to block their requests in the desktop app and print previews. Changing the remote image setting refreshes the file prepared for drag export the next time you hover over or focus Export. Exported HTML blocks scripts and suppresses referrers. PDF and Print use a light palette and the full page width. If an image is still loading after two seconds, PDF export and printing stop with a timeout message.

MDX edits in Live and Source modes parse ranges in the worker without rendering a preview. Side by side and Read render the document. Beyond 128 nested JSX elements, the preview shows escaped source with a "Nested MDX shown as source" marker. The source remains editable.

Use Command on macOS and Control on Windows and Linux for the common shortcuts:

- Open: Command/Control+O
- Save: Command/Control+S
- Read or edit: Command/Control+E
- Command palette: Command/Control+Shift+P
- Find: Command/Control+F
- Find Next and Find Previous: Command/Control+G and Command/Control+Shift+G. In Read, these reuse the last query after closing Find.
- Open Quickly: Command/Control+Shift+O. Tab moves to the scope button. Enter or Space switches scope.
- Outline: Command/Control+Alt+Shift+O, or Outline in the pane footer. The picker marks the current heading.
- Editing modes: Command/Control+Alt+1, 2, or 3

- Find and Replace: Command+Option+F on macOS, Control+H elsewhere
- Go to Line: Control+G on macOS, Control+Alt+G elsewhere
- Reopen Closed Tab: Command/Control+Shift+T
- Next and Previous File in Folder: Command+Option+Shift+Down and Up on macOS, Control+Alt+Shift+Down and Up elsewhere
- Switch to Last Active Tab: Command/Control+Shift+F6.
- Headings 1 to 6 and Body: Control+Command+1 to 6 and 0 on macOS, Control+Shift+1 to 6 and 0 elsewhere
- Toggle Task: Command/Control+L. This replaces the editor's Select Line binding.

The command palette lists every menu command that applies to the current document, with its shortcut.

## Write

The Format menu holds the writing commands. Each one edits the Markdown source as a single undoable change and leaves the file's line endings and untouched lines alone. They are available while editing, not in Read view or in a read-only file.

- Bold, Italic, Strikethrough, Code and Link wrap the selection. Italic on bold text makes it bold and italic, and Bold on italic text does the same. Code uses a longer run of backticks when the selection already holds one. Link escapes a bracket in the selection that would end the link text early.
- Heading 1 to 6, Body, Bulleted List, Numbered List, Task List and Block Quote toggle on the current line or the selected lines. Blank lines are skipped.
- Code Block fences the selection and stays inside a surrounding quote or list item.
- Horizontal Rule inserts a rule on its own line.
- Insert Footnote adds the next unused number at the cursor and its definition at the end of the document. Existing footnotes are never renumbered.
- Toggle Task flips `[ ]` and `[x]` on the current or selected lines. In Read view it acts on the task you have focused or selected, and clicking a checkbox does the same.
- Insert Image opens a file picker and leaves the caret in the image's empty description, so you can type it straight away. An image already inside the project is linked where it is. Any other image is copied to the folder named by `image-folder`, which defaults to `assets` beside the document. In an Astro project, set `image-folder = public/images` to copy into `public/images` and insert `/images/name.png`.
- Format > Table inserts a table, adds, deletes and moves rows, adds and deletes columns, and sets a column's alignment. Table commands change only the rows and cells they must; they never re-align the table. Tab and Shift+Tab move between cells.

Pasting or dropping an image into a document that has not been saved yet asks you to save first, then inserts the image.

Typing a backtick, asterisk, underscore, tilde or dollar sign over a selection wraps the selection, as brackets and quotes do. Typing the asterisk twice makes it bold. With nothing selected, and in code, frontmatter, link addresses and JSX, the character is typed as usual.

Pasting a web address over selected text makes the selection a link to it. An address with unbalanced parentheses is written between angle brackets so the link stays valid.

In a list, Tab and Shift+Tab move the whole item one level in or out. Enter on an empty item leaves the list.

In an MDX document, Command/Control+/ writes a JSX comment, `{/* */}`. In Markdown it writes an HTML comment.

The spelling checker reads prose. It skips code, frontmatter, link addresses, HTML tags and JSX.

Live preview shows the Markdown source of whatever the cursor is in and renders the rest. It renders reference links that the document defines, bare web addresses, footnote markers, indented code and text struck with one or two tildes. Command/Control-click opens a link, and on a footnote marker it jumps between the reference and its note. Clicking a line of a rendered code block puts the cursor on that line. An image stays on screen while its source is edited, and a new address replaces the picture once it loads.

View > Wrap Source Lines and View > Source Line Numbers change how Source and Side by side show the Markdown text. Lines wrap and there are no numbers unless you change them. The same settings are `source-wrap` and `source-line-numbers` in the config file. Live always wraps and never shows numbers.

Edit > Copy As copies the selection, or the whole document when nothing is selected, as Markdown, as HTML source, or as formatted text for Mail, Slack and documents. Edit > Paste as Markdown converts copied HTML or spreadsheet cells. It prefers a rectangular HTML table and accepts plain text with at least two tab-separated rows and columns of equal width. The first row becomes the header. Undo removes the table in one step. Ordinary paste still accepts text and images. Copy as HTML and Copy as Formatted remove absolute local URLs from the clipboard HTML.

The pane footer shows words, characters and estimated reading time for the document, and for the selection when there is one. It counts prose only: frontmatter, fenced code, MDX imports, JSX tags, link URLs and HTML tags are left out.

Read and the editor use three-dash YAML front matter fences with optional trailing whitespace. A line of three dots inside the block leaves it open. View > Fold and Unfold collapse the heading section, code fence or frontmatter at the cursor. Fold All Sections and Unfold All do the same for the whole document. Folding only changes the view, and Find opens a folded section when a match is inside it. Folds stay in place when you switch to another tab and back.

## Files and tabs

- The Markdown files beside the active document are listed under the tabs in the tab sidebar, or behind a folder button with top tabs. View > Files in This Folder moves to the list. Hidden files and subfolders are left out. `folder-files = false` turns it off.
- File > Copy Path and Copy Relative Path. The relative path is from the Git repository root.
- File > Duplicate saves the current text to a new file and opens it in a new tab.
- File > Rename or Move moves the file on disk and keeps the tab, its undo history, scroll position and pin. It saves pending edits first. Choose an unused destination, or change the capitalization of the current name. Move requires an exclusive rename on the same volume. To put the document on another volume, save a copy. If the document has relative links or images and the folder changes, a notice says so; links are not rewritten.
- File > Reopen Closed Tab brings back the most recently closed saved document. The list lasts until you quit.
- Right-click a tab for Close Other Tabs and Close Tabs Below (Close Tabs to the Right with top tabs). Pinned tabs stay open.
- Pinned files reopen on launch without delaying the document you asked for. That document opens first. Each pinned tab loads when it is first shown. A pin keeps the alias you opened it through.
- Open Quickly also searches the last 100 files you opened and shows when each was last opened. File > Open Recent > Clear Menu clears this history too.
- Selecting several files in Finder or Explorer opens all of them.
- A new document suggests the folder of the document you were working in when you save it.
- Share saves pending edits before opening the share sheet.
- Make SimpleMD the Default Markdown App, in the SimpleMD menu on macOS and the Help menu elsewhere, asks the system to open `.md`, `.markdown`, `.mdown`, `.mkd` and `.mdx` files with SimpleMD. macOS may ask you to confirm. On Windows it opens Default apps in Settings for you to choose SimpleMD.

## Quick Look on macOS

Packaged macOS apps include preview and thumbnail extensions. They work with
SimpleMD closed and need no Accessibility or Automation permission. Both accept
Markdown and MDX, never plain text. The preview reads at most 4 MB and shows a
truncation note. Thumbnails read at most 64 KB and draw a title card with Core Text.

The preview uses the shared static renderer for highlighted code, math and inert MDX. Mermaid fences remain code. It embeds permitted local raster images and shows placeholders for unavailable images. It never executes document code or loads remote images. A timeout or rendering error falls back to escaped source with a notice.

On November 14, 2026, headless requests on macOS 27.2 selected the installed
SimpleMD thumbnail extension for `.md` and `.mdx` and produced its title cards.
Finder can use these cards when macOS selects SimpleMD. Existing cached icons
may persist, and installing another Markdown app can change type classification
or provider selection. This check had SimpleMD as the resolved opener and no
registered FluxMarkdown extension. It does not establish selection with
FluxMarkdown active or verify Finder's visible icons. See the
[routing report](native/quicklook/evidence/thumbnails/REPORT.md).

When another previewer such as FluxMarkdown is installed, choose SimpleMD in
System Settings > General > Login Items & Extensions > Quick Look. macOS may
keep the existing previewer selected after installing SimpleMD.

## File-manager integration

The app stays resident in the tray for warm file opens. Launch at Login is optional and off by default. Closing a normal document window hides it after settling edits; Quit exits the app. Clicking the tray icon shows or hides the current window.

macOS file previews belong to the Quick Look preview and thumbnail extensions described in [the spec](../docs/specs/quick-look.md). Quick Look works independently of the running app. The Accessibility hook, Automation fallback, preview permission guidance, and preview-only global shortcut have been removed. Extension packaging and fixture qualification remain separate checks.

The reading view uses normal app activation and Dock visibility. Space and Escape do not dismiss it. Command/Control+E switches to editing.

On Windows and Linux, use File > Open, Open With, drag and drop, file associations, or an explicit command-line file path. The global shortcut was only for the removed selection preview, so it is removed on every platform. See the [Linux integration guide](integrations/linux/README.md) for desktop entries and AppImage setup. Tray availability depends on the desktop and session, including Wayland.

## Windows limits

Release installers target x64 only. Open Quickly searches tabs, recents, Git and the active folder; Everywhere adds no machine-wide Windows search. Native Share, Look Up and the system find pasteboard are macOS-only. In-app Find works on Windows. Some command-palette shortcut hints still show Mac symbols; use Control in place of Command.

Windows saves preserve document bytes but do not explicitly preserve NTFS ACLs, alternate data streams or other Windows metadata. The CLI and URL handler reject UNC and device paths; use local drive paths. Explorer previews do not load neighboring or remote images. Their MDX imports and JSX can appear differently from the app and Mac Quick Look, but remain inert. See [preview limits](../docs/specs/windows-preview.md#user-visible-limits).

## Develop and check

Use the pinned Bun 1.4.4, Node.js 24, and native Rust with edition 2024 support. Use the MSVC Rust toolchain and C++ build tools on Windows. Use a glibc Linux build host for Linux artifacts. The host-checking scripts reject mismatched Bun and Rust architectures, musl targets, cross-compilation, and universal macOS packages.

Run these inside `app/`, or use the same commands through the root package scripts:

```sh
bun install --frozen-lockfile
bun run build:native
bun run start
bun run typecheck
bun run test
bun run test:packaging
bun run check:rust
bun run test:rust
```

`start` builds the JavaScript app and opens Electron. It does not build Rust. If your shell sets `ELECTRON_RUN_AS_NODE`, unset it before starting Electron. The helper is optional for opening files. On macOS, saving an existing file uses it to preserve metadata when available. Development helper lookup uses `native/target/release/`; `build:native` copies the matching host binary there after building it under `native/target/<rust-host>/release/`.

The build emits `dist/main.mjs`, a compile-cache bootstrap that imports `main-app.mjs`. A persistent Node worker handles Markdown rendering. `dist/render-worker.mjs` and shared chunks ship with the app through the `dist/**/*` package glob. The top-level `dist/render-core.js` is excluded from app.asar. Quick Look extensions and the Windows preview DLL embed their own browser render-core bundles. Bun bundles the app's renderer libraries; `electron-updater` remains a runtime dependency in `package.json`.

The source is divided into `src/main/`, `src/renderer/`, `src/shared/`, and `native/`. Main and renderer changes share a document-ID protocol for rendering, saves, disk-change acknowledgement, and document readiness. Keep that protocol aligned across the preload bridge.

After integrating and building the app, run the user-flow smoke script from this directory:

```sh
bun run build
bun scripts/verify-smoke.ts
```

The script uses temporary fixtures and an isolated `SMD_USER_DATA` profile. That development-only mode disables login changes and OS recent-document writes. It requires a build containing the isolation contract. It retains results, logs, screenshots, and PDFs in the temporary directory reported by the script. PDF text assertions require `pdftotext`. It does not test installed file associations or Quick Look extensions. The `bytes-` cases exercise exact editor and saved bytes, read-only encodings, paste, undo/redo, tables, tasks and macOS metadata. They require the native helper on macOS. To check local blog files without changing them, set `SMD_BYTE_BLOG_DIR` to their directory and run `bun scripts/verify-smoke.ts bytes-blog-`. The script saves temporary copies and compares both copies and originals with the original bytes.

For local performance investigation, `bun run bench` runs the benchmark script. Its render budgets are measured under Bun. It then prints the same render samples taken in the app's own runtime, the Node inside Electron, as `info` lines with no budget. Record the exact revision, host, cold or warm state, fixture, and measured completion marker before comparing results. A half Dock bounce remains a target to measure after integration. It has not been proved by this packaging work. This guide makes no latency, energy-use, or battery-life guarantee.

## Performance gates

Run `bun run perf:gate` from the repository root or this directory. It builds the app, generates deterministic fixtures, builds the measurement helper, and opens isolated Electron profiles. It prints the JSON receipt path last. Keep the Mac plugged in and avoid typing in the test windows. The full run opens many documents and can take several minutes.

The receipt contains every sample, marker, cache state, assertion failure, fixture digest, build hash, and host detail. A full run also records the render bench lines under Bun and under the app's Node in `render`. No gate reads them. The `diagnostics` record holds cold-launch stage times, memory with the syntax highlighter loaded, and idle wakeups while hidden. No gate reads it either. `--only=highlight-memory` and `--only=idle` run those two alone. Gates use the targets in `docs/PLAN.md`. A failed gate exits nonzero. The harness measures Read and Live tab switches, typing in one and two panes, and five-tab memory. These checks exist; their presence does not establish a passing result. `bun run bench.ts --perf-gate --smoke` runs a reduced local GUI check without enforcing absolute thresholds. Hosted macOS CI compiles that entrypoint and runs its protocol, fixture, and statistics tests because the runner has no stable logged-in GUI session.

Memory uses five settled samples of every PID from `app.getAppMetrics()`. The separate `perf-memory` binary in the existing Rust package reads macOS `proc_pid_rusage` physical footprint and resident size. On Windows it counts private resident pages with `QueryWorkingSet` and records total resident pages beside them. It does not run the save-metadata helper, `footprint`, or `vmmap`. Values use decimal MB. RSS is diagnostic, not the gate.

Typing uses Event Timing for trusted `keydown` and `beforeinput` events in a 100k-character document. The receipt keeps p50, p95, p99, raw entries, trusted event counts, and the separate beforeinput-to-rAF lower bound. The API omits durations below 16 ms and rounds reported durations to 8 ms. Censored quantiles report bounds; missing API support cannot pass a gate. Each case verifies the complete editor text and saved bytes after typing, burst input, selection movement, backspace, undo, paste, and CDP composition. Composition still needs native IME qualification.

The opening benchmarks and read-mode smoke cases now use `read` instead of the removed `peek` intent. They retain the same read rendering, streaming, cache states, and completion markers. The app now shows a normal Dock icon for reads, so cold launch and hidden-window opens include normal app activation. They do not measure Quick Look.

First-readable is a separate double-rAF marker after mount. It does not await diagrams or font readiness. The existing `documentReady` marker keeps its meaning. The current worker highlights before sending its payload, so that cost remains in first-readable measurements. Process-cold tests do not purge the OS file cache. The receipt identifies the development bundle and records ASAR as absent; it does not qualify a packaged installation.

## Package locally

```sh
bun run pack:plan
bun run pack
bun run dist
```

Both packaging commands build JavaScript and the Rust helper first. The helper build uses an explicit host triple and target directory, so a foreign `CARGO_BUILD_TARGET` or `CARGO_TARGET_DIR` cannot select a different packaged helper. Extra resources include the helper, CLI, MIT license and third-party notices. Windows also ships the preview DLL and its install, uninstall and path scripts. macOS embeds Quick Look extensions in `Contents/PlugIns`. Use these scripts instead of invoking electron-builder directly.

`pack` creates an unpacked app. `dist` uses the platform's configured targets:

| Build host | Targets |
| --- | --- |
| macOS | DMG and ZIP |
| Windows | NSIS installer |
| Linux | AppImage and DEB |

Output goes to `app/release/`. A build only targets the host's current architecture. Build separately on each OS and architecture you intend to support.

Local scripts default to `CSC_IDENTITY_AUTO_DISCOVERY=false`, `mac.identity="-"`, `mac.notarize=false`, `dmg.sign=false`, `win.signExecutable=false`, and `publish=never`. An explicit `SIMPLEMD_SIGN_IDENTITY` opts into Developer ID signing. They discard inherited signing and publishing credentials before building. Windows resource metadata and icons remain enabled. The scripts can download build tools; they never request notarization or upload a release. `pack:plan` reads the Rust host and prints the unsigned configuration without compiling, packaging, or importing electron-builder.

macOS packages use ad-hoc signing by default. To sign with the supplied identity:

```sh
SIMPLEMD_SIGN_IDENTITY='Developer ID Application: Jonathan Reed (AJ9VWBRNZN)' bun run pack
```

The `afterPack` hook builds universal arm64 and x86_64 Quick Look extensions with
Command Line Tools and a macOS 13 minimum. It bundles the preview JavaScript,
signs each extension with hardened runtime and App Sandbox only, then copies
them into `Contents/PlugIns`. Developer ID signing uses a secure timestamp.
Electron's signing pass skips PlugIns and signs the enclosing app with the same
identity. The `afterSign` hook verifies the app recursively and checks extension
architectures, deployment targets, host-matched versions, identities, timestamps, and entitlements. Local packaging also verifies the final app after the builder returns.
Neither path notarizes or publishes.

`build/entitlements.mac.plist` and `build/entitlements.mac.inherit.plist` give the main app and Electron helpers JIT support. Neither grants Apple Events access. Neither file adds unsigned executable memory or library-validation exceptions. The packaging and release scripts use these signing inputs. Before signed distribution, inspect the main app, Electron helpers, and Rust helper signatures and entitlements in the exact package, then test saves and Quick Look behavior. The [release script](../docs/release.md) implements signing, notarization and Gatekeeper checks; each release still needs its own package and installed-app checks. Quick Look never inherits either file. Clean-Mac downloaded-app acceptance and macOS 13 runtime behavior remain release checks. Intel Macs are unsupported; universal extension slices do not qualify an Intel app.

## CI and remaining gates

After packaging, check the archived render worker under Electron from the repository root:

```sh
bun run test:asar /absolute/path/to/app.asar
```

This launches a temporary Electron harness with an isolated profile, without starting SimpleMD's login integration. It checks that the bootstrap, main bundle, worker, and shared chunks match the current `dist`, remain packed, and render highlighted TypeScript and Python fences through the worker protocol. It retains the archive hash, runtime result, HTML, and logs in the reported temporary directory. This checks Electron's ASAR worker loader. It does not launch the packaged app's normal UI or establish trust, permissions, or installed behavior.

The [desktop workflow](../.github/workflows/desktop.yml) installs locked dependencies, runs TypeScript, Bun and Rust checks, and verifies the render worker in the unsigned packages. Native runners cover macOS arm64, Windows x64 and Linux x64. The Windows job reuses one NSIS installer for install and uninstall verification. Build and test jobs pin Bun 1.4.4 and Rust 1.98.0. The lint command requires the pinned canary build. Run `npm exec --yes --package=bun@1.4.5-canary.20261205.1 -- bun run lint` for the same check CI runs. With stable Bun, `bun run lint` prints this requirement and exits. The macOS runner labels follow the [GitHub runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).

Artifacts remain workflow attachments for seven days. The workflow has read-only repository permissions and no release job. The ordinary desktop jobs do not run the graphical smoke script, benchmarks or installer checks. A separate Windows preview job installs and uninstalls its NSIS artifact and checks per-user preview registration. These hosted checks do not replace owner checks on Windows hardware. Windows arm64 and Linux arm64 are accepted by the host-only script but are outside this CI matrix.

No Windows or Linux desktop runtime has been verified from this Mac. Treat window controls, tray behavior, file associations, local image loading, and printing as external QA gates until they run on those systems. Packaging configuration and passing unit tests are separate evidence from an installed application.

## License

[MIT](../LICENSE). Copyright 2026 Jonathan Ray Reed.
