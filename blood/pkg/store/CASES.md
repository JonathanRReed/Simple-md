# Old app cases

The source is `app/test` at ac7a976. "Native" means a Blood test on generated files or copies on this Mac. "Simulated" means the same Blood code with the test disk. These tests use the old examples as data. They do not run Electron, Rust helpers or the TypeScript suite.

## Byte tests

- `open_tests.blood` reads all 15 fixtures. It also tries to overwrite copies of invalid-utf8, utf16le, utf16be, utf16le-bom and utf16be-bom. The five refusals leave every byte intact.
- `save_tests.blood` takes the line two insertion, undo and redo from `byte-text` for lf, crlf, cr, mixed, bom-crlf, no-final-newline, astral, binary-looking and irregular-table. It compares the files after each save. The metadata fixture runs the three replacements from `files`, with mode 0640, an xattr, Finder tags and an ACL. The test skips backdating and checking mtime.
- Left out of `byte-text` are pasted ending selection, grouped deletion, simultaneous edit formatting and reload of only endings or BOM. Those tests drive CodeMirror. The store receives the snapshot after these choices.

## Files, conflicts and save

| Old test file | Cases taken | Cases left out and why |
| --- | --- | --- |
| files | Native private mode, symlink, retargeted parent, stale baseline, deletion, five encoded files, metadata, hard link (saved, with the number of other links). Simulated concurrent writer. | The two Windows retry cases need Windows. No simultaneous pair of live saves, repeated watcher registration or folder warning UI. The invalid external revision is tested as a watch event, not a save. A conflict can retain a sibling. |
| conflict-copy | Native exact incoming and mine bytes, refusal at the same path and its symlink. | The UI chooses the error sentence. |
| save-exchange | Native symlink and linked target. Simulated replacement during publication, second replacement during rollback, creation, write, metadata, close, displaced read, failed removal and both unsupported publication methods. | No truncate on an exclusive empty file. Unsupported replacement goes in steps (`names_tests.blood`), where the old app kept a copy. No live read-only second writer, read-only directory injection or separate helper. No separate helper failures before launch, after swap, on foreign writes or at exit. No paired faults at rollback, returned read, newer restoration or sibling retention. SIGKILL samples creation and replacement without forcing prepared, published, rolled-back and newer-restored phases. |
| file-metadata | Simulated link fallback for absent and arrived destinations. Native occupied destination. | No forced cross-volume link, failed link, unlink after link or source removal race. Save As, Recreate and Duplicate share create. Live move and copy-tier removal belong to file actions. |
| metadata-warning | Simulated metadata failure. | The text is saved and the notice names what was lost, like the old app's warning. |
| directory-sync | Simulated document sync and failure. | Report failure or conflict. Export create and replace belong to the exporter. |
| concurrent-files | Simulated write between final comparison and exchange, including displaced byte comparison. | No cache. No timed mid-read replacement, mid-read write, retry bound or scripted symlink check order. |
| read-once | Native oversized sparse file and exact reads. | No read call counts, coarse timestamp cache, mid-read growth injection or stat-only refresh. The store rereads bytes. |
| long-names | Native 255-byte component, create and replacement. | Fixed sibling name. No truncation algorithm, Unicode component matrix, longest recovery name, move or export tests. |
| busy-file | Native two writes before the quiet interval. Simulated writer during save. | No live slow stream. Polling cannot prove another writer has closed its handle. |
| missing-files | Native watch deletion, missing target at save, exclusive create when occupied. | Locked close choices, clearing dirty state, accepting restored content, renderer notices and stale registry replies need a session. |
| permission-recovery | Native save refusal on a read-only file. | No live permission toggle in a renderer. |
| recovery-journal | Native interrupted draft, second active journal, exact replay, damaged tail, saved cleanup, changed disk refusal and undo. Simulated full disk and short writes. | No stdin quit, saved-note watcher setup, second crash deduplication, retry after cleanup failure or aggregate capacity test. Independent logs can yield duplicate drafts. |
| watch-names, watch-order, watch-session | Native stable sample, dirty and clean change, invalid encoding, replacement, move and deletion. | All event ordering, registration, case spelling, hidden tabs, highlight state, follow mode, repaint, coalescing and network timing cases need the watcher or session in the app. This package polls on request. |

The remaining saving cases in `FEATURES.md` concern other layers. The store omits all tests in `first-autosave`, `dormant-save`, `document-session`, `file-actions`, `files-tabs-dom`, `data-safety-dom`, `flush-waiters`, `lifecycle`, `lifecycle-driver`, `quit-safety` and `plain-error`. They test scheduling, dialogs, moves, locking, tabs, IPC, deadlines, shutdown and wording.

## Three-way merge

`merge_tests.blood` takes all 19 calls in `three-way-merge`. Each runs in both orders. The 11 clean cases are unchanged, local only, disk only, identical edits, top and bottom, mixed endings with BOM, insertion after BOM, no final newline, adding a final newline, shared overlap and identical insertion. The eight conflicts are two regions, partial overlap, insertions in the middle, at the start, at the end and into an empty file, insertion inside replacement and oversized input. The tests compare the exact result or region count and all three originals. They omit the old per-side hunk counters and wall-clock assertion. The store adds word substitutions, competing edits to a word and changed word count.
