# Editor coverage

The window still opens in Read. A partial result means a reader action or a session test covers part of the feature. The missing rows come from checking the app commands in `app/menus.blood` and `app/input.blood` against the Editor list in `FEATURES.md`.

| ID | Status | Check |
|---|---|---|
| TAB-40 | partly | Cmd-N opens an empty reader window. The session test creates an untitled draft. |
| READ-55 | missing | No Read or Edit command. |
| READ-100 | missing | The reader drive double-clicks to select a word. |
| READ-60 | missing | No Live Preview command. |
| READ-61 | missing | No split editor. |
| READ-62 | missing | No Source command. |
| SIDE-01 | missing | No second pane to scroll. |
| SRC-08 | missing | No Go to Line command. |
| SRC-09 | missing | Folding is outside this task. |
| SRC-24 | missing | The reader wraps code. Source has no layout yet. |
| SRC-04 | missing | No list continuation on Return. |
| SRC-06 | missing | No list indent on Tab. |
| SRC-07 | missing | No list outdent on Shift-Tab. |
| SRC-02 | missing | No delimiter handling on a selection. |
| FMT-14 | missing | No Bold command. |
| FMT-15 | missing | No Italic command. |
| FMT-18 | missing | No Link command. |
| FMT-19 | missing | No Heading command. |
| FMT-30 | missing | No Code Block command. |
| FMT-33 | missing | The reader draws task boxes without changing the file. |
| FMT-47 | missing | No Insert Table command. |
| FMT-07 | missing | No table cell navigation. |
| FMT-46 | missing | No Format Table command. |
| CLIP-01 | missing | No link paste over a selection. |
| CLIP-03 | missing | No table paste. |
| CLIP-15 | missing | No image insertion. |
| CLIP-23 | partly | The reader drive copied Markdown markers from a selection. No whole document fallback. |
| FIND-15 | missing | The reader supports Find only. |
| FIND-17 | missing | No Replace All command. |
| SPELL-01 | missing | No editor spelling check. |
| VIM-02 | missing | Vim is outside this task. |
| SAVE-07 | partly | The session saved and restored the BOM fixture. An outside BOM change requires a choice. |
| SAVE-08 | partly | The session preserved mixed endings and used the dominant ending for pasted lines. |
| SAVE-56 | partly | The session compared saved bytes after undo on ten editable fixtures and 41 corpus files. It refused five encoded files. |
| SAVE-14 | partly | Session tests supplied clock values for first edit protection and the 900 ms deadline. The worker wrote a temporary file. |
| SAVE-240 | partly | Session tests saved snapshots and created a file exclusively. No menu or panel. |
| SAVE-31 | missing | No Duplicate command. |
| SAVE-32 | missing | No Move command. |
| SAVE-41 | partly | The headless app recovered acknowledged edits. A session test reopened an untitled draft. No startup scan in the window. |
| SAVE-228 | partly | A session test retried an occupied destination under a new name. No buttons. |
| SAVE-232 | partly | Session tests kept conflicting versions and merged disjoint edits. No comparison or resolution controls. |
| LINK-01 | missing | Link checking is outside this task. |
