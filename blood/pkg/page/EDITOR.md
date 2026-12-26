# Editor coverage

These results apply to a guarded window on a generated file. The app still starts in Read. Works means the listed action has a check. Partly means the action differs from 0.5.0 or only part of it has a check. The window proof uses a real inactive AppKit window, private clipboard and supplied panel results. Session tests run without a window.

| ID | Status | Check |
|---|---|---|
| TAB-40 | partly | The window proof used Cmd-N, typed and recovered an untitled draft. Only one document can enter editing per launch. |
| READ-55 | works | The window proof used Cmd-E and checked the accessible text on return to Source. |
| READ-100 | partly | The guarded double click uses the reader block hit. The first visible byte can follow hidden Markdown. |
| READ-60 | partly | The window switched with menu 59. Seven pictures and the caret walk cover ordinary constructs. Long targets and complex blocks need work. |
| READ-61 | missing | No split editor. |
| READ-62 | works | The window switched with menu 51, typed and saved. The menu binds Cmd-Option-3. |
| SIDE-01 | missing | No second pane. |
| SRC-08 | partly | A session test checks line three. The Control-G prompt needs a person. |
| SRC-09 | missing | Folding is outside the brief. |
| SRC-24 | partly | The page test follows a wrapped caret. Wrap and numbers have menu toggles. No saved preference. |
| SRC-04 | partly | Session cases continue tasks, quotes and ordered items, and leave empty items. No nested numbering proof. |
| SRC-06 | partly | Session tests cover ordered and quoted indent. The first item and complex parents differ. |
| SRC-07 | partly | A session test outdents a child. No complete subtree suite. |
| SRC-02 | partly | The session wraps five delimiters. Protected contexts and multiple cursors are incomplete. |
| FMT-14 | works | The window used Cmd-B and undo. Session tests cover nested stars and the final newline. |
| FMT-15 | works | The window used Cmd-I inside bold and undid it. Session tests distinguish single and double stars. |
| FMT-18 | partly | The session escapes brackets and selects the target. Removing an existing link is missing. |
| FMT-19 | partly | The session preserves a quote prefix. The random app loop toggles headings. No metadata exclusion proof. |
| FMT-30 | partly | The session picks a fence longer than the embedded backticks. Removing a fence from inside its block needs work. |
| FMT-33 | partly | Session tests change only task markers in a mixed selection. No MDX exclusions. |
| FMT-47 | works | The session inserts the old two-column example between paragraphs. |
| FMT-07 | partly | The session moves forward and backward across a delimiter. The full table lexer cases remain open. |
| FMT-46 | partly | The session checks minimum widths and alignment. Widths use bytes. |
| CLIP-01 | partly | The session checks the link bytes. The window routes a plain web address over selected text. No general clipboard test. |
| CLIP-03 | partly | The session prefers a rectangular HTML table to TSV, preserves empty cells and escapes pipes. Mixed content needs work. |
| CLIP-15 | partly | The window inserted a relative reference to a local PNG and undid it. It does not copy the asset into the document folder. |
| CLIP-23 | partly | The reader drive copied markers. The editor supports a whole document fallback. No editor pasteboard comparison. |
| FIND-15 | partly | The menu opens a native prompt. No interactive preview of matches. |
| FIND-17 | partly | The session replaces literal matches in one undo step. The timed case runs the plan and session only. |
| SPELL-01 | missing | No system spelling check. |
| VIM-02 | missing | Vim is outside the brief. |
| SAVE-07 | works | The BOM fixture survived save and undo. The outside BOM test covers undo, redo and recovery. |
| SAVE-08 | works | The session preserves mixed endings and uses the dominant ending on paste. |
| SAVE-56 | works | Ten editable fixtures and 41 corpus copies matched after saving the edit and saving the undo. Five encoded fixtures refused editing. |
| SAVE-14 | partly | Supplied clock values test first edit protection and the 900 ms deadline. The worker writes to a private file. No real-time deadline distribution. |
| SAVE-240 | partly | The inactive window saved with Cmd-S and Save As to an unused name. Replacing an existing destination is unsupported. |
| SAVE-31 | missing | No Duplicate command. |
| SAVE-32 | missing | No Move command. |
| SAVE-41 | partly | Two kill proofs and an untitled window restart passed. Startup offers one recovered draft per launch. |
| SAVE-228 | partly | Cmd-S retries, Save As creates a copy, and the session reports a slow write. No independent copy worker when a volume stalls. |
| SAVE-232 | partly | Session tests retain conflicting versions and reject stale comparisons. The window shows two excerpts and offers File menu choices. No full comparison view. |
| LINK-01 | missing | Link checking is outside the brief. |
