# store

Blood 0.0.23. Open files, save snapshots, journal edits, recover drafts, watch a path and merge text. No UI. The calling app owns scheduling and the choice of which version to keep.

## Use

Provide `store.Native` and `store.Mac` at the root. Grant the store dependency `allow_ffi: true`. The portable code asks for `store.Disk`. Its Mac implementation calls 169 lines of C in `native/files.c`. The kill supervisor and plain write comparison use another 51 lines of test C.

This example runs on a worker. The editor sends a snapshot and the file it opened. It keeps its document and any later edits.

```blood
fn write_snapshot(base: store.File, move shot: text.Snapshot) -> u64
    needs { store.Disk } fails { store.Problem } {
    defer shot.close()
    store.save(base, shot)?
    shot.state
}
```

- `open(path)` reads a regular file up to 64 MiB through a nonblocking descriptor. It checks the descriptor and the path again after reading. Keep the returned `File` as the baseline. It includes bytes, original and resolved names, device, inode, size, times in nanoseconds, mode, link count and writable flag. Copy its bytes into `text.Document.open`. Use read-only mode for damaged UTF-8, NUL or no write access.
- `save(base, shot)` writes `read_file` bytes to an exclusive sibling. It copies ownership, ordinary permissions, ACL, extended attributes and creation time before F_FULLFSYNC. It rechecks the path and bytes, swaps the resolved target with renamex_np, verifies displaced bytes, syncs the directory, checks both files again and removes the old version. A link stays a link. It refuses multiple hard links and encoded baselines. A metadata error stops the save.
- A failed exchange check tries to restore the displaced file if our bytes still occupy the target. A second replacement can leave the foreign version at the target and its predecessor under the sibling name. `Problem.Conflict(path)` identifies a retained name. Inspect both files before deciding. A volume without swap gets a named copy instead of a blind replacement. `create(path, shot)` uses RENAME_EXCL or a hard link for new files and conflict copies. It never requests overwrite. Full, ReadOnly, Missing, Busy and Occupied are distinct errors.
- Mark only the returned snapshot state saved. Before the next save, reopen and check the new baseline against the saved snapshot. Keep the journal if anything differs or a call fails. A directory sync error after new publication can leave a complete new file.
- `watch(move file)` keeps an open descriptor. Call `poll(monotonic_ms, dirty)` on a worker. It waits for equal observations at least 80 ms apart. It reports unchanged, reload, conflict, replacement, moved path, deletion, permission loss or invalid text. Check `sample()` for the observed bytes or error. Re-arm after accepting a change and close the old watcher. A writer can pause longer than the interval.
- `merge(base, local, disk)` returns exact clean text or all three originals and a conflict count. It uses unique line anchors, preserves endings and handles a leading BOM separately. It accepts disjoint word substitutions with identical whitespace. Ambiguous overlaps require a choice. The combined limit for nontrivial diffs is 4,000,000 UTF-8 bytes, stricter than the old UTF-16 count.

## Recovery

Pass `begin(dir, absolute_document_path, shot)` a dedicated absolute subdirectory of the app's private support folder. Its parent must exist. Use an empty document path for untitled text. Give each session its own journal. The directory uses 0700 and new files use 0600. An exclusive lock excludes other sessions. The initial full snapshot and path are flushed before begin returns.

After each nonempty edit, undo or redo, call `record(doc, delta)` while the revision still matches. Send the result to a FIFO channel. On a worker, `drain` appends batches of up to 256 records, then fully flushes each batch. Read its written and durable revision counters with acquire ordering. Closing the input drains it. Handle worker or send failure immediately and keep the current document. Never call an edit stored just because it entered the channel.

For direct control use `Journal.append`, `flush`, `compact`, `retire` and `close`. Compaction writes and syncs the replacement before removing the previous file. Retire only after saving that exact revision with no pending edits. Closing alone leaves the log. A write failure stops further appends to that stream. Begin a fresh checkpoint from the live document. The 512 MiB limit applies per journal. There is no automatic eviction.

On startup enumerate `drafts(dir)`. Call `recover(log)` for each. Skip Busy files. Recovery verifies a chained FNV-1a checksum over the base and each record and stops at the first incomplete or bad record. A damaged header fails. A damaged tail sets `torn`. Inspect `disk` before choosing. `take_document()` transfers the rebuilt document with undo history. Replay keeps the text of each edit, without the original grouping, selections or redo stack. `clear_saved()` rereads disk and refuses a difference or torn tail. Otherwise close the draft. Interrupted cleanup can leave duplicates.

## Evidence and limits

See [legacy cases](CASES.md). Run these from this directory.

```sh
../../bloodw check store
../../bloodw lint store
../../tools/light ../../bloodw test --engine native --release -k 'store.'
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 145 -- "$PWD/bench/kills.sh" 5000
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 95 -- "$PWD/bench/kills.sh" 0
```

Two queued batches on an Apple M4 Pro running macOS 27.4 recovered every reported byte after 5,000 and 5,000 SIGKILLs. The harness used the store at 6d5ae46 and the supervisor in 00634c5. Starting loads were 10.62 and 8.96. Each child appended up to 32 alternating bytes, acknowledged each completed append over a pipe, and attempted creation at 16 and replacement at 32. The supervisor chose an acknowledgement and a random delay, killed the child, reopened its log and compared the recovered prefix. It checked complete file contents when present. This does not test keystrokes still in memory, a kill before the first append, concurrent external writers or physical power loss.

Two finite verify models cover a single competing writer and interruption around append and flush. The simulated disk injects I/O error, full disk, lost unflushed data and partial writes at operation boundaries. It also exercises a second writer during rollback. These are bounded tests. Power loss relies on the volume honoring F_FULLFSYNC, atomic rename and directory fsync. There is no guarantee for unsent edits, a malicious writer changing private staging names, an open descriptor writing after final comparison, or a volume that lies about durability. A crash can leave a sibling. Never remove one based on its name alone.

## Measurements

The queued zero-count command above ran on the same M4 Pro and macOS 27.4, load 9.23 / 9.58 / 9.96, release opt 3. Inputs were generated files of ASCII a bytes. Times are milliseconds. With 7 or 11 samples the nearest-rank p95 equals the maximum.

| Operation | Runs | p50 | p95 | Max | p95 target |
| --- | ---: | ---: | ---: | ---: | ---: |
| Insert x, encode and enqueue | 100,000 | 0.0010 | 0.001292 | 0.220 | <0.05 |
| Through write | 200 | 0.0403 | 0.0618 | 0.150 | <10 |
| Through full flush | 200 | 4.050 | 5.052 | 6.956 | |
| Save 5 MB | 11 | 9.097 | 9.757 | 9.757 | |
| Plain 5 MB | 11 | 6.358 | 6.487 | 6.487 | |
| Save 50 MB | 11 | 51.390 | 58.939 | 58.939 | |
| Plain 50 MB | 11 | 28.516 | 41.452 | 41.452 | |
| Recover 5 MB plus 100,000 inserts | 7 | 99.119 | 100.207 | 100.207 | <200 |

The first 200 edits waited individually for the worker's durable revision. The remaining edits ran as a burst. The write and flush columns measure isolated edits after journal startup. They do not bound latency under backlog. Recovery includes rereading the file and rebuilding undo. The benchmark checked the resulting 5,100,000 bytes after each run. Each one-byte addition writes 41 journal bytes. Including the initial checkpoint, the log occupied 9,100,157 bytes for 100,000 additions, about 91 bytes per character before filesystem overhead. Plain means one write, F_FULLFSYNC, close and rename. Save includes verification and metadata. Both start with the baseline in memory.
