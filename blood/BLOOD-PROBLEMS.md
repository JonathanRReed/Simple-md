# Problems met in Blood 0.0.23

Local notes. Nothing here has been reported. Each entry: what happens, the smallest example, what we do instead.

## Desktop multiline editing

In 0.0.23, mount a pane and put `v.editor("source", "Markdown", book, pane)`
inside `v.scroll`. Focus the field and send `.Commit { text: "x" }` to
`Scene.input_with`. The automatic field edit path accepts only `.SingleLine`.
The same guard in `pkg/ui/slab/field.blood` skips the caret, selection and
IME rectangle. The application must call `Scene.edit_document` itself.
One field has one style. See `spikes/editor/main.blood` for the adapter and
`surface.blood` for an alternative with styled runs.

## macOS text replacement and limits

Call `insertText:@"é" replacementRange:NSMakeRange(0, 1)` with the caret
at the end of "abc". The host sends only the committed text. The application
cannot tell that the input method wanted to replace "a". Both this method
and `setMarkedText:selectedRange:replacementRange:` discard the range in
`pkg/ui/mac/shell_mac.m`. The substring method returns only marked text.
A client that needs reconversion must supply its own document range bridge.

A single commit of 1,024 ASCII bytes exceeds the 1,023 byte payload in
`ui_ime.h`. The host also has 16 outstanding commit slots. There is no
overflow event to tell the editor about a lost suffix or commit. These
limits come from source inspection. Route long input through a lossless
bridge and test the boundaries before using this path for user documents.
