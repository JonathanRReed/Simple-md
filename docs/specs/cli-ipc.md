# CLI, IPC and URL scheme

Milestone 6. Security review required before merge.

## Shape

A small Rust `simplemd` executable. On a warm start it connects to the running app, sends one framed request, and exits after acknowledgment. It never starts a second Electron process on the warm path. Electron's single-instance lock still settles cold-start races. Only the primary instance opens the IPC server, after it holds the lock.

## Transport

- macOS and Linux: a Unix socket in a per-user runtime directory with mode `0700`, using a short path.
- Windows: `\\.\pipe\simplemd-<user-SID>` with an explicit current-user ACL. A SID in the name alone is not authorization.
- Every request carries a protocol version and request ID. Frames are capped at 1 MiB, except for stdin payloads (see below). A connection secret lives in the protected runtime directory. No TCP listener.
- Cold path: try to connect. If that fails, launch the app through the platform mechanism and retry for a bounded window. Report failure on stderr. Never delete a socket just because one connection timed out. Check ownership and liveness before cleaning up a stale endpoint.

## Commands

| Command | Contract |
| --- | --- |
| `simplemd file.md` | Resolve against the CLI's cwd and send an absolute path. Exit 0 only after the app accepts the open. A missing path in an existing folder opens an unsaved draft bound to that path. The first save uses that destination without a dialog and never replaces an intervening file. Missing parent folders remain errors. Support `--` before paths that start with `-`. Explicit CLI opens accept any text file, not only Markdown extensions, so git's `COMMIT_EDITMSG` works. |
| `simplemd a.md b.mdx c.md` | Open every positional path in order, including shell-expanded globs. Focus the last accepted file. Validate every path even if another fails, then return an error if any failed. |
| `simplemd file.md:42`, `simplemd file.md#heading` | Treat `:N` as a line number only when the literal path does not exist. `#slug` uses the same slugger as the renderer. Each positional file has its own suffix. |
| `simplemd -` | Read stdin as UTF-8, capped at 10 MiB. Send the bytes over IPC, not argv. Open an unsaved document with no disk location. `--stdin-name` sets the display name and Markdown or MDX mode. Save suggestions preserve that name’s extension and the folder active at draft creation. Stdin cannot be combined with positional files. |
| `simplemd --wait file.md` | Hold a waiter token on the document ID. Saving does not end the wait. Closing the tab, or a confirmed discard, does. A cancelled close keeps waiting. The app staying in the tray does not block completion. Save As and Rename or Move keep the token. With several files, one caller waits until all its document tokens complete. Several callers can wait on one document. App or IPC failure exits nonzero. |
| `simplemd --wait -` | Like the above, for an unsaved stdin document. Saving needs an explicit destination. |
| `simplemd --follow -` | The authenticated `follow` request carries a display name. After `accepted`, each frame holds up to 32 KiB of complete UTF-8 sequences. The client waits for `received` before sending another text frame. A single NUL byte ends input. SimpleMD sends `closed` after publishing the final update, or when the tab closes or the app quits. Up to four streams can run at once, with a 1 MiB input limit and at least 125 ms between render starts per stream. A live document opens in Read without taking focus. It stays read-only until the stream ends. Draft bytes stay out of crash recovery. |
| `simplemd export file.md --format html -o out.html` | Shares the export pipeline without a visible editor. Atomic output write. Explicit overwrite policy. Logs go to stderr. |
| `simplemd export file.md --format pdf -o out.pdf` | Uses Electron's print pipeline in a hidden export job that never swaps the user's active document. Exits once the PDF is written. If images are still loading after two seconds, exits with an error and leaves the destination untouched. |

Exit codes: 0 success, 1 operational failure, 2 usage error. A Ctrl-C in the waiting terminal is not document completion.

`$EDITOR='simplemd --wait'` is the supported editor integration.

## Install

- macOS: a menu item installs a symlink to the bundled binary, the same way VS Code installs `code`.
- Windows: the installer adds it to the user PATH.
- Linux: the package installs it on PATH.

## URL scheme

- `simplemd://open?path=<absolute>&line=<n>` or `&heading=<slug>`. `open` is the only action. No export, write, wait or config actions.
- The path must be absolute, exist, and be a supported file type. Validate it after decoding.
- Windows registers the handler as `"SimpleMD.exe" -- "%1"` so a URL cannot inject arguments.
- Raycast and Alfred get documented script commands that call the CLI or URL scheme. No extension packages.

Source: `.audit/research/e-os-integration.md`, "CLI architecture" (local only).

## Version 1 multi-file extension

One authenticated request opens a batch:

```json
{"version":1,"id":"example","secret":"<connection secret>","command":"open-many","wait":true,"files":[{"path":"/work/a.md","line":12,"create":true},{"path":"/work/b.mdx","heading":"example","create":true}]}
```

The existing 1 MiB frame cap applies to the complete request. Each target requires a local absolute path. `line` and `heading` remain mutually exclusive. `create` defaults to false and must be a boolean. Single-file `open` accepts the same `create` flag. Older clients that omit it still require an existing file. The Rust client requests creation for explicit paths only; export and URL opens still require existing files.

The app sends one `accepted` response after every open succeeds. A waited batch sends one `closed` response after all its document tokens complete, including repeated paths. Disconnecting removes all of that caller’s tokens. A failed batch reports an error and removes its waiters; successfully opened tabs remain open. A heading target on a new empty draft fails because that heading does not exist.
