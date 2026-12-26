# markdown

The Markdown of the editor: one tree that Read, Live Preview, outline, find, link check, tables and export all use, so they can't disagree. Pure Blood, no Mac code, no files, no clock (`caps: []`).

**Our own, not built on Blood's `md`.** `md` gives HTML or events without the places of markers, starts from the beginning after every key, and fails 26 of the 1,403 official examples. An editor needs the place of every `*` and must read only what changed. We still use Blood's `html` package for the names of entities.

## What it promises

- **Exact.** Every example of CommonMark 0.31.2 and GitHub Flavored Markdown passes, and random documents give the HTML of `cmark` and `cmark-gfm`, but for the differences listed below.
- **Every byte is in the tree.** The tokens joined together are the source. Each marker, space and line break has its own place, also behind tabs, in quotes in lists, with CRLF and lone CR.
- **An edit reads only what it touches.** The new tree is the one a fresh parse gives, shares the rest with the old tree, and says which blocks changed. A definition far away reads just those stretches again that use its label.
- **All cores give the tree of one pass.** The first screen can be read alone, before the rest.
- **Linear time and no crash, whatever the bytes.** See the limits.
- **Nothing in a document is run or fetched.** Raw HTML is data.

## API

```text
parse(text, options) -> Tree                          Options.github()  .gfm()  .commonmark()
parse_all(snapshot, options, stop) -> Option<Tree>    all cores; set `stop` from another thread to end it
glimpse(content, options, at, bytes) -> Glimpse       the first screen, or the one around `at`: tree from sure
Tree.edited(content, delta) -> (Tree, Changes)        Changes: parts lists labels
Tree.close()                                          the old tree stays right for the old text until then

Tree.tokens(from, to) { token => }                    kind value from to; `cell()` for a PLAIN_CELL
Tree.nodes_around(at)                                 what the cursor touches, the outermost first
Tree.headings_in(text)                                level from to title anchor raw
Tree.links(text)   .definitions(text)                 where they lead
Tree.shown_text(text, from, to)                       what a reader sees: words, find, copy
Tree.html_nodes(text)                                 raw HTML: name attributes places parent
Tree.to_html(text, HtmlOptions)                       safe unless `raw` is set
```

- Positions are byte offsets, the same as in `text`. `kinds.blood` lists what a token can be. A kind below 128 covers source, the others open (even) or close (odd) a node and take no bytes.
- A plain table cell is one token, `PLAIN_CELL`, with the `|` before it. How it is aligned stands in the header row.
- `Changes.parts` are stretches of the old text and the new one with their blocks, counted from the start. Everything outside of them only moved. `lists` are lists that turned loose or tight further on, `labels` are definitions that came, went or changed. A part can start inside a long table or code block. The numbers after a new item of an ordered list shift without being reported.
- A `Glimpse` from the start is final up to `sure`, but for links whose label is defined further on and lists that turn loose later. In the middle of a document its start is a guess, so replace it when `parse_all` is done.
- `Tree` and `Glimpse` are linear: the compiler makes sure they are closed.

## Example

```blood
let shot = doc.snapshot()                       // sent to another thread through a Channel
let first = markdown.glimpse(shot.text(), markdown.Options.github(), 0, 8000)
let tree = markdown.parse_all(shot, markdown.Options.github(), stop) ?? { return }
// Somebody types.
let delta = doc.edit([typed], [], context)?
let (next, changes) = tree.edited(doc.text(), delta)
tree.close()
for part in changes.parts { layout.replace(part.old_block, part.old_blocks, part.block, part.blocks) }
```

`read_tests.blood` runs the whole of it.

## What the reader of raw HTML must decide

This package only says what is there. Before showing it, a policy must decide:

- which elements and attributes to show; GitHub's list is in `../../../app/src/shared/sanitizer-policy.ts`. Never `<script>`, `<style>`, `<iframe>`, `on...` attributes;
- which addresses may be opened or loaded. `is_safe_address` only refuses the ones that run something. Whether a picture from the web is fetched is a question of privacy;
- what to do with an element without an end tag (`end` is empty) and with a stray end tag. A browser repairs them, and GitHub shows the repaired page;
- `id` and `name`, which GitHub gives the prefix `user-content-`.

## Limits

| | |
|---|---|
| Containers in containers | 1,000, and at most 100 new ones in a line. Deeper marks are text |
| A link label | 1,000 bytes |
| `(` in a link target | 32 deep |
| Backticks around code | 80, as on GitHub (1,000 with `commonmark()`) |
| Columns of a table | 65,535 |
| Empty cells the HTML writer adds | 524,288 in a document |
| What definitions add to HTML | 10 times the document, at least 1 MB. Links after that lead nowhere |
| Raw HTML elements in each other | an end tag looks 512 elements back |

Two labels are the same when a 64-bit number made from them is.

## Differences from the reference parsers

Where github.com and its published parser differ, github.com wins. From `cmark-gfm`:

- `[^a *b*]` that is no footnote keeps its words. `cmark-gfm` loses them.
- a `|` in the name of a footnote inside a table, and an e-mail address in the text of a footnote reference that doesn't exist, stay as written.
- `[x]` is a task only at the start of an item, and only its own box says whether it is done. `gfm()` copies the slips of `cmark-gfm`, `github()` doesn't.
- a task or `:-` beside a vertical tab or form feed, a task behind a byte order mark, `1- [x]`, a NUL in a bare address.
- a declaration or CDATA behind an unclosed `<!--` is still read as one.

From both: no link inside a link, no `title=""` for an empty title, U+FFFE and U+FFFF as whole characters. From `cmark` 0.31.2: a definition whose title doesn't end its line. The judge has two shortcuts of the reference parsers switched off (`judge/build.sh` says which and why), because they break the specification.

Not yet as on github.com: ` ```math ` is a code block for the reader to draw, `\{` keeps its backslash inside formulas, frontmatter is code and not a table. Not checked against github.com itself: an alert with nothing but its mark. MDX has no support yet.

## How it works

- `parse.blood`, `lines.blood`, `blocks.blood`, `paragraphs.blood`, `tables.blood`: one pass over the lines. A tree is a row of 4-byte tokens, cut into segments of about 2 KB at places where no paragraph is open. A segment knows which blocks are open at its start.
- `inline.blood`, `links.blood`, `extras.blood`, `finish.blood`: text inside blocks. SIMD finds the next byte that can start something.
- `edit.blood`, `relink.blood`, `lists.blood`, `changes.blood`: after an edit, reading starts one segment before it and ends where the open blocks are the same as before.
- `parallel.blood`, `glimpse.blood`: pieces start as if no block were open. Where that was wrong, the piece before goes on until both agree.
- `raw_html.blood`, `outline.blood`, `read.blood`, `html*.blood`: what the views ask for, and HTML.
- `check.blood`, `proof.blood`: the engine's own proof.

## Tests

`./alone test -k 'markdown'` runs the tests and the official examples. `alone` mirrors this package and `text` into a small workspace first, so the compiler doesn't load the whole project. `./try.sh` builds `build/mdbench` and runs the examples. Its commands are listed in `bench/main.blood`: `edits`, `pieces`, `noise` and `hostile` prove the engine for as long as you like. `judge/build.sh` builds the judge from clones of `cmark` 0.31.2 and `cmark-gfm` 0.29.0.gfm.14 in `~/.t3/projects/simple-md-blood/oracle`, `judge/round.sh` compares random documents and shrinks what differs, `judge/pages.py` compares with 41 pages saved from github.com. `bench/run.sh` does all of it and the measurements through the queue.

## Numbers

Apple M4 Pro, macOS 27.4, commit `55fa7c2`, optimized (`--release --opt 3`), one queued run of `bench/run.sh` with other work on the machine (load 12 to 15). Milliseconds, p50 / p95 / max.

| 5 MB | One core (25 runs) | All cores (100 runs) | First screen, p50: start / middle | Tree, of the source | `cmark-gfm` p50 (11 runs) | Blood's `md` p50 (5 runs) |
|---|---|---|---|---|---|---|
| target | 12 | 4 | 0.2 | 100% | | |
| prose | 5.7 / 7.0 / 7.3 | 1.5 / 1.9 / 2.2 | 0.007 / 0.011 | 33% | 45.6 | 6.4 |
| tables | 8.8 / 9.4 / 10.9 | 2.1 / 3.0 / 3.4 | 0.014 / 0.019 | 92% | 204.1 | 10.8 |
| code | 3.0 / 3.1 / 3.2 | 1.0 / 1.2 / 1.5 | 0.005 / 0.007 | 12% | 8.2 | 3.0 |
| README files | 11.1 / 11.6 / 12.6 | 2.7 / 4.1 / 4.6 | 0.014 / 0.021 | 55% | 38.2 | 14.5 |
| one giant line | 2.9 / 3.1 / 3.3 | 3.4 / 3.7 / 4.1 | 0.004 / 0.004 | 11% | 40.9 | 4.1 |
| Chinese | 1.7 / 2.2 / 2.2 | 0.7 / 0.9 / 2.0 | 0.003 / 0.005 | 12% | 7.4 | **1.4** |
| prose, 50 MB | 57.8 / 59.0 / 59.0 (5 runs) | 10.2 / 14.7 / 21.3 (20 runs) | 0.007 / 0.012 | 33% | | |

`md` writes HTML in that time and we build a tree with every place; `cmark-gfm` builds its tree.

| One typed character, tree and report | p50 / p95 / max |
|---|---|
| target | 0.05 p95 in ordinary blocks, 1 at worst |
| prose of 5 MB | 0.006 / 0.007 / 0.031 |
| prose of 50 MB | 0.008 / 0.009 / 0.054 |
| `*`, 5 MB | 0.006 / 0.007 / 0.044 |
| Enter, 5 MB | 0.006 / 0.007 / 0.044 |
| table of 5,000 rows | 0.023 / 0.027 / 0.106 |
| code block of 20,000 lines | 0.003 / 0.004 / 0.017 |
| list 40 deep | 0.013 / 0.015 / 0.040 |
| list of 100,000 items | 0.012 / 0.014 / 0.049 |
| address of a definition used 1,000 times | 0.011 / 0.014 / 0.044 |
| its label | 0.162 / 0.186 / 0.213 |
| **one line of 5 MB** | **3.7 / 3.8 / 4.0** |
| **a code fence opened before 5 MB** | **3.2 / 7.1 / 7.2** |

Missed, and why:

- The last two rows. A paragraph is read as a whole, and an open fence changes every block after it. Both are still one frame.
- README files: the worst of 25 runs on one core is 12.6, p95 with all cores 4.1. The medians are inside the target.
- Blood's `md` is faster with Chinese on one core and equal with code. There, both only look for the next byte that matters. Looking at 64 bytes at once didn't help and cost prose 15%, so it isn't in. With all cores we are ahead.
- One giant line is not split between cores.

The same run proved: 1,403 of 1,403 examples (in the tests); 3,153,797 edits in 88,000 documents gave the tree of a fresh parse; 40,000 documents read in pieces and as a first screen agreed with one pass; 1,200,000 documents of random bytes found no fault; no hostile form got slower than its size from 1 MB to 10 MB. Of 2,000,000 random documents against each parser, 3,314 differed from `cmark-gfm` and 453 from `cmark`. Shrunk, all are of the kinds listed above. 34 of the 41 pages from github.com are the same, and all 41 have the same anchors. The other 7 differ where a browser repairs broken raw HTML, in ` ```math ` and in `\{`.

## Notices

The rules for emphasis, links and blocks follow cmark and cmark-gfm (BSD-2-Clause, Copyright (c) 2014 John MacFarlane; Copyright (c) GitHub, Inc.), written anew in Blood. `fold_table.blood` and a part of `unicode_tables.blood` come from Blood's `md` (MIT, Copyright (c) 2026 Anomaly), `emoji_table.blood` from gemoji (MIT, Copyright (c) Titus Wormer; Copyright (c) 2019 GitHub, Inc.). The licences of the examples are in `examples/README.md`.
