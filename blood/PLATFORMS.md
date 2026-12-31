# SimpleMD Blood by platform

One codebase runs on macOS (Apple Silicon), Linux (Ubuntu x86-64), and
Windows (x64). All three systems share the same Blood core for Markdown,
MDX, the editor, commands, tabs, split panes, page breaks, saving,
private recovery journals, file watching, word-level change tracking,
and hardened read-only Git HEAD comparison.

See [installation and removal](README.md) for the Mac disk image and ZIP,
the Windows installer and portable ZIP, and the Ubuntu package and tar archive.
You can choose Launch at Login,
Autosave, and the default app in Settings. The editor opens at 860 by
700 points unless the profile has a saved size. Try two notes called
`Plan.md`: the tab strip puts the differing parent folder first so tabs
stay distinct in a narrow window.

## What works on which system

| Capability | macOS (Apple Silicon) | Linux (x86-64) | Windows (x64, NTFS) |
| :--- | :--- | :--- | :--- |
| Reading, editing, Live Preview, Side by Side, Source, Vim, MDX, diagrams, maths, tables | Yes | Yes | Yes |
| Safe saving, atomic publication, private recovery journals, forced-stop recovery | Yes (`renamex_np` swap/excl, `F_FULLFSYNC`) | Yes (`renameat2` exchange/excl, `fsync`) | Yes (`step_in` + `MoveFileExW` write-through, `FlushFileBuffers`) |
| Metadata preservation across saves | Owner, group, mode, ACL, xattrs, birth time | Owner, group, mode, POSIX ACL, `user.*` xattrs (`birth_time_lost` reported honestly) | Inherited/protected NTFS DACL, owner check, Alternate Data Streams, attributes, creation time |
| Advisory per-folder save lock (no lock file, 500 ms bounded) | Yes (`flock`, `O_CLOEXEC`) | Yes (`flock`, `O_CLOEXEC`) | Yes (`Local\simplemd-dir-<hash>` named mutex, `WAIT_ABANDONED` recovery) |
| File watching (80 ms settle, post-save rewatch, symlink target folder, external rename tracking) | Yes (kqueue + `F_GETPATH`) | Yes (`inotify` + `/proc/self/fd`) | Yes (`ReadDirectoryChangesW` on file dir, parent dir, and symlink target dir + `OpenFileById`) |
| Word-level changes, Show Deleted, removal popup (Copy / Restore / Escape), next/prev change keys (`Cmd+Opt` / `Ctrl+Alt` Up/Down), offscreen counts | Yes | Yes | Yes |
| Hardened read-only Compare with Last Commit (Git HEAD, no shell, sanitized env, no hooks/filters/fetch, 2 s timeout, 25 MiB cap) | Yes (trusted system git) | Yes (`/usr/bin/git` or `/usr/local/bin/git`) | Yes (installed Git for Windows via registry / Program Files only, `CREATE_NO_WINDOW`) |
| PDF export, HTML export, printing | Yes (Core Text / Core Graphics / AppKit print) | Yes (Pango/Cairo / Poppler / GTK print) | Yes (DirectWrite / PDF / Win32 print) |
| Open external links (`http`/`https`/`mailto`) & Show in folder | Yes | Yes (`xdg` / `FileManager1`) | Yes (`ShellExecuteW` / Explorer select) |
| Drag-and-drop files & images, clipboard (plain + rich HTML), Find & Replace | Yes | Yes (literal replace) | Yes (literal replace) |
| Spelling | Yes (NSSpellChecker + autocorrect) | Yes (Enchant, no autocorrect) | Yes (Win32 SpellChecker / word list, no autocorrect) |
| Go to Line dialog (`sm_edit_prompt`) | Yes | Yes (GTK dialog) | Yes (Ctrl+G, Enter or Escape) |
| Share menu (`sm_share`) | Yes (AppKit Share Sheet) | Yes (`xdg-desktop-portal` Email) | Saved local files on systems with the Windows Share sheet. The live sheet still needs a Windows check. |
| System Dictionary lookup (`sm_look_up`) | Yes (AppKit Look Up) | Unavailable (macOS-only service) | Unavailable (macOS-only service) |
| Finder Quick Look preview & thumbnail, macOS Dock / status menu | Yes | GTK status icon. No Finder or Dock. | Optional notification icon and menu. No Finder or Dock. |
| Native focus ring on note | Thin, keyboard-only (Tab / keyboard Read) | Thin, keyboard-only (Tab / keyboard Read) | Thin, keyboard-only (Tab / keyboard Read) |

## Mac

The Apple Silicon app uses AppKit, Metal (with CPU fallback), and Core
Text. Native code lives under `app/native/` and `pkg/store/native/`.
Actual input methods, VoiceOver, physical displays, and printers need
interactive desktop checks.

## Linux

The [Ubuntu x86-64 package](linux/APP.md) uses GTK 3 for windows,
keyboard input, menus, and dialogs, and Pango/Cairo with the shared CPU
painter for pages. Enchant loads on the first spelling check, Poppler on
the first print, and libcurl when a remote picture starts.

Saving uses atomic staging, `fsync`, `renameat2(RENAME_EXCHANGE)` when
supported (falling back to exclusive `RENAME_NOREPLACE` or `linkat`),
advisory `flock` per-folder locks (`O_DIRECTORY | O_RDONLY | O_CLOEXEC`,
500 ms bounded, no lock file), private `0700`/`0600` journals with
inherited default POSIX ACL stripping, `user.*` extended attributes,
POSIX ACLs, and `inotify` watching of the file, its parent directory,
and its symlink target directory. Linux kernels cannot restore file
birth time (`btime`), so saves report `birth_time_lost` honestly.

Compare with Last Commit resolves only `/usr/bin/git` or
`/usr/local/bin/git` (never `PATH` or the note folder), runs with no
shell and a minimal environment, blocks hooks/filters/textconv/fetch/bare
repos, and enforces a 2 s timeout and 25 MiB output cap.

System dictionary lookup, automatic spelling correction, and the Mac
Dock menu are unavailable. Physical monitor changes, real mail portal
handoff, assistive devices, and physical printing need checks on the
intended desktop.

## Windows

The [PC checklist](windows/CHECKLIST.md) covers the unsigned x64 ZIP,
verified on real Windows NTFS in GitHub Actions (`windows-latest`).

### Windows paths

Paths keep their drive letter and use forward slashes internally
(`C:/Notes/Plan.md` and `D:/Notes/Plan.md` are separate notes; drive
root is `D:/`). Extended `\\?\` paths are used automatically at 240+
characters so paths well over 260 characters open, save, watch, and
journal cleanly. Network shares (`//server/share`), mapped network
drives (`DRIVE_REMOTE`), drive-relative names (`D:Plan.md`), trailing
dots/spaces, and reserved Win32 device names (`CON`, `NUL`, `NUL .md`,
`COM1`, `LPT9`) are refused.

### Saving, locking, watching, and Git on Windows

Windows has no atomic two-file exchange syscall and denies non-admin
`FlushFileBuffers` on directory handles; `store.save` takes its verified
`step_in` path using exclusive `MoveFileExW(..., MOVEFILE_WRITE_THROUGH)`
without `MOVEFILE_REPLACE_EXISTING`, keeping both versions on disk on
crash or race. Per-folder save locking uses a session-local non-inheritable
named mutex (`Local\simplemd-dir-<sha256>`) hashed from the canonical
folder path, with a 500 ms `WaitForSingleObject` timeout where
`WAIT_ABANDONED` counts as obtained and no lock file is created.
Metadata preservation keeps inherited vs protected NTFS DACLs, checks
owner SID, preserves Alternate Data Streams (`:Zone.Identifier` and
custom streams), creation time, and hidden attributes, and refuses
read-only files cleanly.

Watching uses `ReadDirectoryChangesW` on the note's directory, its
parent directory (for folder renames), and its symlink target directory,
closing the file handle immediately so external atomic replaces are
never blocked and using `OpenFileById` in `sm_moved` (refusing
`$RECYCLE.BIN` and `.Trash`).

#### Encrypted notes on Windows

A note that Windows encrypts (EFS, "Encrypt contents to secure data") stays
encrypted when it is saved. Its recovery file, and the file that Save As,
Duplicate or a save after deletion makes, is encrypted while it is still
empty: with the note's own keys, or for this user if the note is gone. A
recovery file that began plain is replaced by an encrypted one before the
next words are recorded.

If Windows refuses, no file is made. For a recovery file the status line says
that there is none and that the changes should be saved. Save As and Duplicate
stop with a message. This follows Windows' own copy function, which fails with
`ERROR_ENCRYPTION_FAILED` unless the caller allows a plain copy
([Handling Encrypted Files and Directories](https://learn.microsoft.com/en-us/windows/win32/fileio/handling-encrypted-files-and-directories)).
To make a plain copy anyway, copy the note in File Explorer. Move renames on
the same drive, which keeps the encryption, and refuses another drive.

Words can still reach a plain place on disk here:

- An exported PDF, HTML or picture is an ordinary file where you saved it.
- Windows' print queue holds the pages while they print.
- Copied text is in the clipboard, and in clipboard history if that is on.
- A word you teach the spelling checker goes to Windows' own dictionary.
- Windows can keep the app's memory in its page file, in the hibernation file
  or in a crash report. The app writes no crash report itself.
- A plain recovery file from before the note was encrypted is deleted. Its
  old bytes stay on the disk until Windows reuses the space.
- Words typed between the encryption of an open note and the app noticing it.

The app's settings and tab list hold names and places, no text. Search and
charts stay in memory, and the Windows app keeps no cache of them on disk.

Compare with Last Commit resolves only an installed Git for Windows
binary from the Windows registry (`GitForWindows\InstallPath`) or
standard Program Files folders (never `PATH`, cwd, or the note's
folder), spawns with `CreateProcessW` + `CREATE_NO_WINDOW` (zero
console window), a sanitized environment, a Job Object killing the
process tree on timeout or overflow, and the same mandatory hardening
flags as macOS and Linux.

The editor exposes UTF-16 text ranges to UI Automation and accepts IME
composition via IMM32 and TSF. Ctrl+G opens Go to Line. In the editor's
Find field it advances to the next match. F3 also finds the next match.
In Settings, turn on Status icon to put SimpleMD beside the clock.
Click the icon to hide or reveal the window. Right-click for the menu.

[Windows supports sending from unpackaged Win32 apps](https://learn.microsoft.com/en-us/windows/apps/develop/windows-integration/integrate-sharesheet-send).
SimpleMD uses `IDataTransferManagerInterop` with the current window and
passes one [shell file object](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-idataobjectprovider-setdataobject).
It doesn't register a receiving app or require an account. The context
menu offers Share for a saved file when the service is available.
Save edits first. Tests on Linux cover the Windows shell object and a simulated
request. They can't confirm delivery through the Windows Share sheet.

Windows has no equivalent of the Mac Dictionary action in this build.
Hands-on tests on physical Windows 10/11 machines are still needed for
real IME candidate windows, Narrator, per-monitor DPI, and physical
printers.

## Shared limits

Both Linux and Windows share [app/shared](app/shared) for picture
storage (128 MiB bank), image budgets, page coordinates, progress
deadlines, reader labels, settings controls, and project filters.
Settings uses 28-point controls on both desktops. In short windows,
Previous and Next page through the rows. The Up and Down keys follow
the selected row across pages.
The fallback directory walk stops at 20,000 entries or six levels and
skips hidden directories and links.

### Notes on drives and in the cloud

| Drive | What happens | Proof |
| --- | --- | --- |
| SMB share, Linux | Saves in steps, because the share can't swap two files. Its file times aren't compared, only the words, size and file number. Linux itself goes on showing an open note as it was, so the app reads it from the server again before and during each save. A finished save takes its name through a hard link, because a rename there can replace a file that another computer has just made. When an answer gets lost, the app asks the server what is there before it removes anything. If only the capitals of a name change, the server shows the new name after the next save. If another program on this computer wrote the note less than a second before such a change, an empty hidden folder can stay. | `app/proof/share_notes.py` on Samba, `app/proof/share_answers.py` |
| SMB share, Mac | Saves in steps too. A Mac answers from memory while a note is open, so the app closes it and opens it again to ask the server, and doesn't watch the note itself. Before a move it asks the server whether the name is free. While another program on the same Mac holds the note open, a change can show up to 30 s late. In the thousandth of a second between that question and the move, a file somebody puts there is replaced. | `app/proof/share_notes.py` on Samba, job `macos-drives` |
| NFS, Linux | A new note is saved. A save over an existing note is refused: the drive has no rename that leaves an existing file alone. | by hand, versions 3 and 4.2 |
| FAT and exFAT, Linux | Saves in steps. | by hand |
| A drive that fails, hangs or goes away at any step of a save | No words are lost. The window waits 0.8 s at most, then says "The disk is not answering." | `linux/drives.py` |
| Text still in the cloud, Mac | Lists, Open Quickly and saving beside such notes download nothing. | `app/proof/cloud_notes.py`, with a file layer of our own in place of iCloud |
| Text still in the cloud, Windows | Lists, Open Quickly and saving beside such notes download nothing. Checked with real placeholder files and a cloud drive of our own, not with OneDrive. | `windows/cloud_drive.c`, job `windows-cloud-files` |

A command without a window, such as `export`, waits for the drive as long
as it takes. A note named on the command line does too, before the window
opens. No drive of another computer tells the app what is written there,
so the app looks itself at the notes on the screen: every 4 s, at once when
the window comes to the front, and up to 30 s apart when the drive doesn't
answer. The look never downloads a note that is still in the cloud. On an
ordinary disk nothing is asked. Windows can't open notes on a share yet.

During a save these names exist beside a note: `simplemd-conflict-*` (the
new text, for a few milliseconds), `simplemd-old-*` (the old text, only
without a swap), `.simplemd-*` (hidden, for new notes and for clearing
up). None ends in `.md`, so no list, search or Open Quickly shows them,
on this computer or another one. If a drive goes away in the middle, one
can stay. On Mac and Linux the next save clears a copy of our own text
that the app itself left behind. A copy of any other version always stays.

## Repeating the checks

Run from `blood/` with Blood 0.0.23 (`BLOOD_LINUX_SHA256`
`22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a`,
`BLOOD_MACOS_SHA256`
`f211878a859e2c230a952092a10b07979783afc18d68ab321f4ea927c3e34355`):

- Workspace & app check: `./bloodw check && ./app/alone check app`
- Linux full tests & saving proofs: `./linux/tests`, `./linux/package`,
  `./linux/check_fsync_order.sh`, `./linux/check_acl_clamp.sh`,
  `./linux/saving-proofs 2000 <exe>`
- Drives that fail and file shares: `python3 linux/drives.py <exe>` (needs
  FUSE 3), `app/proof/share_notes.py` and `app/proof/cloud_notes.py`. The
  jobs `linux-drives`, `macos-drives` and `windows-cloud-files` in
  `blood.yml` show how to set them up.
- Windows cross-build & saving proofs: `./windows/emit-app && ./windows/build && ./windows/package build/simplemd.exe`,
  `./windows/store-tests store session bench`, and on Windows NTFS:
  `store_native_test.exe`, `test_exclusive_publish.py`,
  `saving_host_test.exe`, `ntfs_saving_tests.py`, and
  `python -B windows/saving-proofs.py 2000 --dir build/windows-store-tests --exe <exe>`
