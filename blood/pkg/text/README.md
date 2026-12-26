# text

The document of the editor: UTF-8 text from 0 bytes to 4 GB that is edited, searched for positions and read by other threads in microseconds. Pure Blood, no Mac code, no files, no clock (`caps: []`).

## What it promises

- **No byte changes by itself.** The file is kept as it was read. Line endings, a byte order mark, NUL bytes and even broken UTF-8 come back exactly.
- **An edit happens completely or not at all.** One that would cut a UTF-8 character in two, or part a CR from its LF, is refused with the position. Nothing is repaired silently.
- **Damaged files are for reading.** If a file isn't valid UTF-8, `file().damaged_at` says where and every edit is refused. `file().nul_at` reports a NUL byte, but the document can still be edited: whether to allow it is up to the app.
- **Every position is found in a few steps**, in bytes, lines and UTF-16 units, however large and however edited the text is.
- **A snapshot never changes** and copies at most 16 KB, whatever the size of the text.
- **Asking about a position never stops the program.** A position past the end means the end.

## API

```text
Document.open(move bytes, Options {}) -> Document     close   text() -> view Content
edit(changes, selections, context) -> Delta           replace(from, to, text) -> Delta
undo() / redo() -> Option<Replay>                     end_step   select_after   mark_saved   is_saved   state   rev
snapshot() -> Snapshot                                Snapshot: text() -> view Content   share   close   rev   state
Content: len line_count sum file | point_at offset_of line_start line_span | utf16_at from_utf16 sum_before | read copy_into bytes read_file
Delta: len splice(i) map(position, .Before or .After)
```

- All positions are byte offsets from the start of the text. The byte order mark isn't part of the text, so nobody can type in front of it. **Save with `read_file`**, which puts it back.
- `edit` takes any number of ranges at once, in order, all in positions of the text before the edit.
- LF, CRLF and lone CR each count as one line break. `file().ending()` is the one the file used most when it was opened.
- `Context.kind` groups undo steps. `Typing` joins the last step when it goes on at the same place within a second and holds no line break. `Deleting` does the same for Backspace and Delete. `Other` is always its own step. Call `end_step` when the caret moves.
- `Replay` holds what an undo or redo changed, and the selections of that moment.
- For a save in the background, take a snapshot, write it, then call `mark_saved(snapshot.state)`. Typing that went on meanwhile still counts as unsaved.
- `Document` and `Snapshot` are linear: the compiler makes sure they are closed.

## Example

```blood
let d = text.Document.open(bytes, text.Options {})?
let caret = text.Selection.caret(5)
let typed = text.Change { from: 5, to: 5, text: "x" }
let delta = d.edit([typed], [caret], text.Context { kind: .Typing, at_ms: now })?
let mark = delta.map(120, .After)
let line = d.text().line_span(d.text().point_at(mark).line)
d.text().read(line.from, line.to) { chunk => out.push_bytes(chunk) }
let shot = d.snapshot() // send it to another thread through a Channel
shot.close()
d.close()
```

## How it works

- `sum.blood`, `scan.blood`: the counts (bytes, line breaks, UTF-16 units, code points) and the SIMD code that makes them. For another count, such as blocks or heights, add a word to `Sum` and to the entry in `nodes.blood`.
- `chunks.blood`: the text store. Chunk 0 is the file. Typed text collects in one open 16 KB buffer. When that is full it is closed for good, and it is given back once neither the text nor the history uses it.
- `nodes.blood`, `tree.blood`: a B+ tree, 32 entries wide, over pieces of at most 4 KB. A CRLF or a character never lies across two pieces, so all counts simply add up. Nodes a living snapshot can see are copied before a change, and reused when the last such snapshot is closed. Hundreds of ranges at once are applied in one walk that builds a new tree.
- `history.blood`, `steps.blood`: undo keeps pieces, not text, so no deleted or replaced text is ever copied.
- `document.blood`, `content.blood`, `snapshot.blood`, `delta.blood`: the public side.

## Tests

`../../bloodw test --engine native --release` runs everything. The property tests compare every edit, undo, redo, lookup, delta and snapshot with a plain byte string, and recount the whole tree, the text store and the history after each step. `prove.sh` runs them over many seeds, `bench/run.sh` runs that and the measurements through the queue. `bench/flat.blood` is the old prototype, for comparison.
