# store

Blood 0.0.23. Open files, save snapshots, journal edits, recover drafts, watch a path and merge text. No UI. The calling app owns scheduling and the choice of which version to keep.

## Use

Provide `store.Native` and `store.Mac` at the root. Grant the store dependency `allow_ffi: true`. The portable code asks for `store.Disk`. Its Mac implementation calls 382 lines of C in `native/files.c` and 254 lines of hardened read-only Git process/stat helpers in `native/git.c`. The kill supervisor and plain write comparison use another 51 lines of test C.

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
- `save(base, shot)` writes `read_file` bytes to an exclusive sibling. It copies ownership, ordinary permissions, ACL, extended attributes and creation time before F_FULLFSYNC. Before the final `open(base.path)` check and swap, it takes a short advisory per-folder lock via `Disk.lock_dir(dir)` and holds it until the swap is verified, rolled back, or cleaned up (`Disk.unlock_dir`). Waiting is bounded to 500 ms in small steps; on timeout or any refusal (such as network mounts or restricted rights), the save continues without the lock and keeps every verification check intact. The lock never replaces a check, never creates a lock file on disk, and never runs on the UI thread. Where two files can't be swapped (Windows), a save leaves the name free for a moment. A save or `reopen(base)` that finds no file then waits for the folder and looks again: a newer version is a conflict, a save still at work is `.Busy`, and only a name that stays free is `.Missing`. It rechecks the path and bytes, swaps the resolved target with renamex_np, verifies displaced bytes, syncs the directory, checks both files again and removes the old version. A link stays a link. It refuses encoded baselines and targets with multiple hard links. The text is saved even when something about the file can't be kept, and the returned `Notice` says what: owner, group, mode, access list, creation date, or attributes by name. Warn once per file. Access never gets wider than before.
- Platform contract for `Disk.lock_dir(dir)` / `Disk.unlock_dir(handle)` (no lock file on disk, ever):
  - **macOS**: opens `dir` with `O_DIRECTORY | O_RDONLY | O_CLOEXEC` and retries `flock(fd, LOCK_EX | LOCK_NB)` in small steps for at most 500 ms, returning `.Busy` on timeout or the mapped error if locking is unsupported/refused. Works across threads and processes; the kernel drops the lock immediately on crash. `unlock_dir` releases the lock and closes `fd`.
  - **Linux**: same as macOS — open the resolved folder with `O_DIRECTORY | O_RDONLY | O_CLOEXEC`, retry `flock(fd, LOCK_EX | LOCK_NB)` in small steps up to 500 ms, return `.Busy` on timeout or the mapped error on refusal (`EOPNOTSUPP`/`ENOSYS`/`EACCES`), and unlock by closing `fd` (kernel drops it on crash).
  - **Windows**: create or open a session-local named mutex (`Local\simplemd-dir-<hash>`) derived from a stable hash (e.g. 64-bit FNV-1a or SHA-256 hex) of the final canonicalized folder path (normalized case and prefix so aliases of the same folder hash identically). Call `WaitForSingleObject(handle, 500)` (never infinite): treat both `WAIT_OBJECT_0` and `WAIT_ABANDONED` as obtained (a prior holder crashed), return `.Busy` on `WAIT_TIMEOUT`, and return the mapped error if creation/wait fails so `save` proceeds without the lock. `unlock_dir` calls `ReleaseMutex` and `CloseHandle`.
- A failed exchange check tries to restore the displaced file if our bytes still occupy the target. A second replacement can leave the foreign version at the target and its predecessor under the sibling name. `Problem.Conflict(path)` identifies a retained name. Inspect both files before deciding. A volume with exclusive rename but no swap saves in steps. The old version moves to `simplemd-old-*`, is checked, the new one takes the free name, then the old one is removed. Another program's version is never overwritten. The document's name is free for a moment; a crash right there leaves both versions under their sibling names. `create(path, shot)` uses RENAME_EXCL or a hard link. If neither is available, creation fails safely. It never requests overwrite. Full, ReadOnly, Missing, Busy and Occupied are distinct errors.
- The window's own thread calls `Native.window()` once. From then on `smd_reader` waits at most 0.8 s for a drive there and gives `.Silent`; a helper thread goes on asking, so the next try finds the file. Other threads, and commands without a window, wait as long as the drive takes.
- On an SMB share the kernel can report two times in turn for one unchanged file. `smd_reader` marks such a file with `SHARE` in its mode, and `unchanged` then leaves the times out. Bytes, size, inode, links, permissions and creation time still have to match. NFS and other drives are compared in full.
- A drive can do a rename and then report an error. An error from a publish is therefore never read as "nothing happened": `save` looks at what is under the staged name first. A staged copy that could not be removed is remembered by path, size and hash, and the next save of any note clears it, only if it still has exactly those bytes.
- Mark only the returned snapshot state saved. Before the next save, reopen and check the new baseline against the saved snapshot. Keep the journal if anything differs or a call fails. A directory sync error after new publication can leave a complete new file.
- `watch(move file)` keeps an open descriptor. Call `poll(monotonic_ms, dirty)` on a worker. It waits for equal observations at least 80 ms apart. It reports unchanged, reload, conflict, replacement, moved path, deletion, permission loss or invalid text. Check `sample()` for the observed bytes or error. Re-arm after accepting a change and close the old watcher. A writer can pause longer than the interval.
- `GitCache` and `GitHeadWatch` read the last committed (`HEAD`) version of a file without a shell, without writing in the repository, and without running hooks, filters, pagers, external diff, fsmonitor, lazy fetches, or network protocols. `native/git.c` passes sanitized environment variables and mandatory safety flags, kills the child process group on timeout (default 2 s) or when output exceeds 25 MiB, and keeps pure-filesystem `HEAD`/ref/worktree metadata stamps so repeated reads with unchanged `HEAD` spawn zero processes. Linux implements the same `fork`/`execvp` + `setpgid`/`kill(-pid, SIGKILL)` contract; Windows should use `CreateProcessW` with a Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`), sanitized environment block, no `cmd.exe`, and the same 2 s / 25 MiB bounds.
- `merge(base, local, disk)` returns exact clean text or all three originals and a conflict count. It uses unique line anchors, preserves endings and handles a leading BOM separately. It accepts disjoint word substitutions with identical whitespace. Ambiguous overlaps require a choice. The combined limit for nontrivial diffs is 4,000,000 UTF-8 bytes, stricter than the old UTF-16 count.

## Recovery

Pass `begin(dir, absolute_document_path, shot)` a dedicated absolute subdirectory of the app's private support folder. Its parent must exist. Use an empty document path for untitled text. Give each session its own journal. For a file that was just opened use `begin_file(dir, file, shot)`. It compares the text with the bytes that were read and then ends the log's name in `-opened`. Compacted, restarted and older logs never have that ending. The directory uses 0700 and new files use 0600. An exclusive lock excludes other sessions. The initial full snapshot and path are flushed before begin returns.

After each nonempty edit, undo or redo, call `record(doc, delta)` while the revision still matches. Send the result to a FIFO channel. On a worker, `drain` appends batches of up to 256 records, then fully flushes each batch. Read its written and durable revision counters with acquire ordering. Closing the input drains it. Handle worker or send failure immediately and keep the current document. Never call an edit stored just because it entered the channel.

For direct control use `Journal.append`, `flush`, `compact`, `retire` and `close`. Compaction writes and syncs the replacement before removing the previous file. Retire only after saving that exact revision with no pending edits. Closing alone leaves the log. A write failure stops further appends to that stream. Begin a fresh checkpoint from the live document. The Mac store allows 64 active drafts and 512 MiB across their journals. A replacement counts in place of the locked journal it succeeds. At capacity the writer returns `DraftLimit` and keeps the older drafts.

On startup enumerate `drafts(dir)`. Call `recover(log)` for each. Skip Busy files. Recovery verifies a chained FNV-1a checksum over the base and each record and stops at the first incomplete or bad record. A damaged header fails. A distinct header marks a literal leading U+FEFF so replay keeps its byte offsets. Older headers still open. A damaged tail sets `torn`. After a durable restart, the original remains beside the new log with a `.damaged` suffix. Inspect `disk` before choosing. `take_document()` transfers the rebuilt document with undo history. Replay keeps the text of each edit, without the original grouping, selections or redo stack. `clear_saved()` rereads disk and refuses a difference or torn tail. `outdated()` is true when such an `-opened` log has no edits and the file holds another readable text that is not empty, so there is nothing to choose. `forget()` checks that again and removes the log. Otherwise close the draft. Interrupted cleanup can leave duplicates.

## Evidence and limits

See [legacy cases](CASES.md). Run these from this directory.

```sh
../../bloodw check store
../../bloodw lint store
../../bloodw test --engine native --release -k 'store.'
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 145 -- "$PWD/bench/kills.sh" 5000
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 95 -- "$PWD/bench/kills.sh" 0
```

Two queued batches on an Apple M4 Pro running macOS 27.4 recovered every reported byte after 5,000 and 5,000 SIGKILLs. The harness used the store at 6d5ae46 and the supervisor in 00634c5. Starting loads were 10.62 and 8.96. Each child appended up to 32 alternating bytes, acknowledged each completed append over a pipe, and attempted creation at 16 and replacement at 32. The supervisor chose an acknowledgement and a random delay, killed the child, reopened its log and compared the recovered prefix. It checked complete file contents when present. This does not test keystrokes still in memory, a kill before the first append, concurrent external writers or physical power loss.

Two finite verify models cover a single competing writer and interruption around append and flush. The simulated disk injects I/O error, full disk, lost unflushed data and partial writes at operation boundaries. It also exercises a second writer during rollback. These are bounded tests. Power loss relies on the volume honoring F_FULLFSYNC, atomic rename and directory fsync. There is no guarantee for unsent edits, a malicious writer changing private staging names, an open descriptor writing after final comparison, or a volume that lies about durability. A crash can leave a sibling. Never remove one based on its name alone.

### Attacks

`~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 600 -- "$PWD/bench/attack.sh"` runs all of these.

- Another process writes the same file while we save, 3,200 rounds: truncate and write, replace, append, and a pause in the middle. Its text was always still there, in the document or in a copy. A program that replaces the file without reading our version first does overwrite ours. We can't stop that. So the app must take an outside version in as an edit that can be undone, never as a fresh start.
- 240 SIGKILLs before the first append, during a burst, compaction, cleanup, and twice in a row in recovery.
- 250,000 random three-way merges in both directions: no word lost, doubled or joined to another.
- HFS+ and exFAT disk images, by hand with `bench/volumes.py`: saving, saving an empty file, 150 to 300 rounds against a writer, and a full disk. These ran before `smd_publish` learned to ask the volume first. These historical results do not cover the current store. Do not run disk image tests on this Mac.

Known limits:

- The earlier plain rename fallback replaced a new arrival in 1 to 3 of 300 race attempts. The store now refuses this fallback. Use Save As on a volume that supports exclusive publication.
- FAT on macOS 27.4: the system's driver hung forever inside `renamex_np` while another process renamed in the same folder, twice in two runs. Nothing was lost, but the call never came back. We now ask the volume what it supports and don't make that call there. Whether plain rename can hang the same way is unknown. Saves run on a worker, so typing goes on; the app must say when a save takes longer than a second. **Don't test this on a Mac in use:** the hang blocked mounting for the whole system until a restart.

An edit is safe once the worker has written it, usually within 0.1 ms. What sits in the channel at a kill is lost: about one keystroke in normal typing, more if the disk stalls. The app should show it when `written` falls behind.

If another program empties a file and waits a second or longer before it writes the rest, an edit typed in that pause is saved first and the rest goes to the replaced file. Programs that write in one go or replace the file are not affected.

## Draft write frequency

The editor used to dispatch all pending journal entries as soon as its worker returned. Slower event loops give a flush time to finish between edits, so the same edit sequence can cause more writes. The first edit still goes straight to the worker. The session groups subsequent edits for at most a 20 ms scheduling interval or 16 queued revisions. Save, close, recovery retries and path changes bypass that interval. The durable revision still advances only after the file flush and name check.

One queued run per row used four parallel 50,000-step seeds. The command from `blood/` was `SIMPLEMD_BLOOD_DRAW=cpu python3 -B app/proof/editor_measure.py mixed 50000 922448 922449 922450 922451`, repeated with `metal`. The harness used frozen source copies of the combined base and the batch change. Counts include the injected failures and retries.

| Revision | Drawing | Starting load, 1/5/15 min | Mean draft write attempts per 50,000 steps |
| --- | --- | --- | ---: |
| f866a0c5 | CPU | 10.13 / 10.43 / 9.03 | 3,723 |
| 8d0dc1b8 | CPU | 8.53 / 9.65 / 9.13 | 3,546.25 |
| f866a0c5 | Metal | 12.20 / 10.54 / 9.31 | 10,105.25 |
| 8d0dc1b8 | Metal | 9.48 / 9.79 / 9.22 | 9,052.5 |

Load differed between runs. These counts describe the measured runs only. They do not establish a fixed rate for human typing.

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
