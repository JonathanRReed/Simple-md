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
| SRC-02 | partly | Five delimiter cases passed. Code, metadata and JSX exemptions and multiple cursors are incomplete. |
| FMT-14 | works | The window used Cmd-B and undo. Session tests cover nested stars and final newlines. |
| FMT-15 | works | The window used Cmd-I inside bold and undid it. Session tests distinguish single and double stars. |
| FMT-18 | partly | The session inserted escaped links and removed a link from its label or URL. Removal across several lines needs work. |
| FMT-19 | partly | The session preserves a quote prefix. The mixed loop toggles headings. Metadata exclusions need work. |
| FMT-30 | works | Tests choose a fence longer than embedded runs and remove backtick or tilde fences from the inside. |
| FMT-33 | partly | Tests change only task markers in a mixed selection. MDX exclusions are incomplete. |
| FMT-47 | works | The session inserts the old two-column example between paragraphs. |
| FMT-07 | partly | Forward and backward movement skips the delimiter without formatting. Not all irregular tables are supported. |
| FMT-46 | partly | Tests cover alignment, escaped pipes, code spans, CJK, combining marks and CRLF quotes. Padding uses estimated monospaced columns. |
| CLIP-01 | partly | The session checks link bytes. Native paste routes a plain web address over a selection. No general clipboard test. |
| CLIP-03 | partly | A rectangular HTML table wins over TSV. Empty cells and pipes survived. Mixed content needs work. |
| CLIP-15 | works | A supplied panel result imported an outside PNG beside the note. Its bytes matched. The next key went inside the description. |
| CLIP-23 | works | navigation checks the private clipboard for Copy as Markdown with an empty selection and again after Select All. The reader drive checks a partial selection. |
| FIND-15 | works | The window opened the native editor bar, rejected an invalid pattern and previewed two matches. |
| FIND-17 | works | Replaced two regex matches around a CJK character and undid them together. A separate test checks dense replacements and mixed endings. |
| SPELL-01 | partly | Source asks NSSpellChecker about visible prose. The exclusion test covers code, URLs and tags. Live underlines and dictionary checks remain open. |
| VIM-02 | missing | Vim is opt-in in 0.5.0. Blood lacks its modal interpreter. |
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

FIND-03 is a Reader ID. The editor bar supports regular expressions and a literal replacement. The rendered reader supports literals and regular expressions within a block. The pattern bar declines empty matches and stops on an invalid pattern, excessive results or a progress timeout.
