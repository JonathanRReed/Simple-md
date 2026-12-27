# Editor coverage

Normal launches open documents in Read. Users can edit files they opened directly. Following a link does not grant write access. The test drivers require a disposable editing folder. Works means the named action passed the check described here. Partly means a known difference or an untested part of that action remains.

| ID | Status | Check |
|---|---|---|
| TAB-40 | works | Cmd-N accepted input. The window proof closed the untitled note, reopened it and saved the recovered bytes. |
| READ-55 | works | Cmd-E switched modes. The window checked the accessible text on return. |
| READ-100 | works | The window double-clicked Title and inserted a letter before the hidden heading marker. |
| READ-60 | partly | Menu 59, the mixed runs and twelve pictures cover Live Preview. Wide targets pan horizontally. Marked text still uses Source during composition. |
| READ-61 | works | The window entered Side by Side through menu 84, edited and undid. The render shows Source left and Read right. |
| READ-62 | works | The window entered Source, typed, checked accessible text and saved. |
| SIDE-01 | works | The window scrolled Source and compared the top block in both panes. |
| SRC-08 | works | navigation sends Control-G with a supplied line number, types on line three and checks the resulting Markdown. The actual prompt needs a person. |
| SRC-09 | works | Source folds the heading at the caret through its children. The page test checks setext, CRLF, a peer and revealing a hidden caret. fold uses the palette, unfolds, edits, undoes and compares saved bytes. Editing clears folds. |
| SRC-24 | works | The page followed a wrapped caret. The window test changed both settings and checked the config file. |
| SRC-04 | works | Session tests cover continuing and ending numbered lists, tasks and quotes, including CRLF. |
| SRC-06 | works | Session tests cover marker width, the first sibling, quotes, children, continuation lines and a selection ending at column zero. |
| SRC-07 | works | The nested subtree returned byte for byte to its previous indentation. |
| SRC-02 | partly | app/proof/writing.py wraps matching selections in Source. Real input methods and all protected contexts still need checks. |
| FMT-14 | works | The window used Cmd-B and undo. Session tests cover nested stars and final newlines. |
| FMT-15 | works | The window used Cmd-I inside bold and undid it. Session tests distinguish single and double stars. |
| FMT-18 | partly | The session inserted escaped links and removed a link from its label or URL. Removal across several lines needs work. |
| FMT-19 | partly | The session preserves a quote prefix. The mixed loop toggles headings. Metadata exclusions need work. |
| FMT-30 | works | Tests choose a fence longer than embedded runs and remove backtick or tilde fences from the inside. |
| FMT-33 | partly | Tests change only task markers in a mixed selection. MDX exclusions are incomplete. |
| FMT-47 | works | The session inserts the old two-column example between paragraphs. |
| FMT-07 | partly | app/proof/writing.py navigates rectangular and ragged tables in Source and Live Preview. Missing cells appear when entered. Formatting widens the header to preserve extra cells. An uneven table still needs a manual check in Live Preview. |
| FMT-46 | partly | Tests cover alignment, escaped pipes, code spans, CJK, combining marks and CRLF quotes. Padding uses estimated monospaced columns. |
| CLIP-01 | partly | app/proof/writing.py pastes a URL with an unmatched parenthesis over a selection and checks undo. The proof uses a private clipboard. |
| CLIP-03 | partly | A rectangular HTML table wins over TSV. Empty cells and pipes survived. Mixed content needs work. |
| CLIP-15 | works | A supplied panel result imported an outside PNG beside the note. Its bytes matched. The next key went inside the description. |
| CLIP-23 | works | navigation checks the private clipboard for Copy as Markdown with an empty selection and again after Select All. The reader drive checks a partial selection. |
| FIND-15 | works | The window opened the native editor bar, rejected an invalid pattern and previewed two matches. |
| FIND-17 | works | app/proof/actions replaces two matches around a CJK character, then checks capture groups in a selection. It undoes each replacement in one step. |
| SPELL-01 | partly | Source asks NSSpellChecker about visible prose. The exclusion test covers code, URLs and tags. Live underlines and dictionary checks remain open. |
| VIM-02 | works | Edit > Vim Mode enables Normal, Insert, Visual and Visual Line in all three editors. See the command table below. |
| SAVE-07 | works | BOM fixtures passed. Outside BOM changes survived undo, redo and recovery. |
| SAVE-08 | works | The session preserves mixed endings and uses the dominant ending on paste. |
| SAVE-56 | works | Ten editable fixtures and 41 corpus copies matched after saving the edit and saving the undo. Five encoded fixtures refused editing. |
| SAVE-14 | works | Session tests supplied clock values for first edit protection and the 900 ms deadline and verified file bytes. |
| SAVE-240 | works | The window used Cmd-S, a new name and a supplied Replace confirmation. A stale destination failed without overwriting a competitor. |
| SAVE-31 | works | The active text opened in a second tab and the copied bytes matched. |
| SAVE-32 | partly | The window saved pending input and renamed a file. The store refuses occupied names and stale sources. Cross-volume moves are unsupported. |
| SAVE-41 | works | A restart recovered all three unsaved drafts. The mixed kill proof checked each document after interruption. |
| SAVE-228 | partly | A held save finished after Save As without reclaiming the document. No test of an actual stalled volume. |
| SAVE-232 | partly | Compare Versions shows both texts with the same actions as File. Session tests verify conflicting versions and stale comparison rejection. The sheet needs a manual trial. |
| LINK-01 | works | app/proof/links checks files, pictures, fragments and footnotes in an unsaved buffer. It rejects a FIFO and paths outside the folder, filters issues and edits the selected source line. |

FIND-03 is a Reader ID. The editor bar supports whole words, a selection scope and numbered capture groups in replacements. The rendered reader supports literals and regular expressions within a block. The pattern bar declines empty matches and stops on an invalid pattern, excessive results or a progress timeout.

## Editing checks

The editor copies a bounded piece of the document each turn and matches
on a worker. A newer query cancels the previous job. Literal queries
show provisional matches in the viewport. Regex and whole word queries
wait for the full result. An automatic scan updates the highlights and count.
It never selects text. Find Next, Find Previous and Return in the
Find field move the selection.

Complete Link uses the current document's reference and footnote labels,
heading anchors, and open or recent sibling file names. For a link to a
heading in another file, open the sibling file first. Ambiguous prefixes
leave the document alone.

The native correction check reads the Mac's spelling, quote and text
replacement settings. A reply must still match the document revision
and caret. The editor skips lines with nonprose tokens. The private
window test supplies one deterministic correction. A person still needs
to try the system dictionary, custom replacements and input methods.

### Vim Mode

Vim starts off. Turn it on in Edit or set `vim = true` in the profile.
The mode appears in the footer. Escape returns to Normal. The editor
retains its own save and undo commands.

[Expected edits](../../app/proof/vim.tsv) lists starting text, keys,
result and undo count. The first column refers to the Vim reference
chapters on [motions](https://vimhelp.org/motion.txt.html),
[changes](https://vimhelp.org/change.txt.html),
[insert](https://vimhelp.org/insert.txt.html),
[visual selection](https://vimhelp.org/visual.txt.html),
[search](https://vimhelp.org/pattern.txt.html) and
[repeat](https://vimhelp.org/repeat.txt.html).

Run `python3 -B app/proof/vim.py "$bin"` in the Mac queue.
The proof checks the same 28 cases in all three editors. The system
Vim 9.1 comparison starts at line one, column one. It covers 27 of the
expected results. The remaining case deletes a joined emoji as one Mac
grapheme. The tested change and insertion undo together. Search is literal. Block selection, macros, Ex commands, custom
mappings and the full set of motions and text objects remain open.

### Regression checks

Run these commands through the Mac queue in the Blood directory with
an absolute executable path. Use `tools/proofs` for the separate
`writing_window.py` cases. The delayed race tests require a private
copy of the app built with `writing_instrument.py` in worker mode.

```sh
python3 -B app/proof/writing_bytes.py "$bin"
python3 -B app/proof/writing_edges.py "$bin"
python3 -B app/proof/editor_cursors.py "$bin"
python3 -B app/proof/vim_reference.py "$bin"
python3 -B app/proof/transactions.py build
python3 -B app/proof/transactions.py 882771 300000
python3 -B app/proof/vim_random.py 975310 2500
python3 -B app/proof/vim_random.py 361958 2200
python3 -B app/proof/vim_random.py 772905 3000
python3 -B app/proof/writing_mutations.py
```

The transaction build replaces journal output in its temporary copy.
It constructs an independent string from the bytes and ordered changes
declared before each document edit. It compares the resulting bytes and
checks the text and all selections through undo, redo and a second undo.
This tests the declared ranges. The separate examples check that commands
chose the correct ranges. The mixed and interruption proofs use journals.

The 51 command paths cover typing, Backspace, forward Delete, Tab,
Shift+Tab, Return, Cut, Paste, Paste as Markdown, plain paste, completing
a link, comments, bold, italic, strike, inline code, links, fences, tasks,
headings 1 through 6, body, bullets, numbered lists, task lists, quotes,
rules, footnotes, both line moves, duplicate line, table insertion and
formatting, row and column insertion, deletion, moves and four alignments.
Native image import, correction, Find and Vim have separate checks.

The cursor proof uses 1, 2 and 200 selections for arrows, word and line
movement, command arrows, Home, End, page movement, extending a selection,
typing, Tab, Return, space, deletion, inline styles, links, Copy, Cut and
the three paste commands. It checks a fresh drag replaces old selections.
The image proof clicks 90 percent across the actual picture and checks
the byte offset before typing. The previous keyboard and label click
checks passed even when the object hit handler was removed.

The reader treats a pipe immediately after a backslash as cell text even
when another backslash precedes it. A pipe without a backslash splits the
cell even between backticks. The editor uses the same separator check.
Format Table leaves the table alone when padding would split paired
backtick runs. Alignment touches only the selected delimiter cell.

The 236 reference sequences compare the resulting document. In one
case Vim's `:normal!` stops at a failed downward motion on the last line.
The test checks that batch behavior and compares a separate paste command
with the editor. The generated cases also send independent commands after
an impossible motion. They compare bytes, caret, unnamed register and
register a against installed Vim with user settings disabled.
