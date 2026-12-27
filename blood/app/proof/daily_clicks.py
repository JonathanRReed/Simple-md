"""Live sends exact destinations to the headless link handler. No browser opens."""
from drive_cases import prove, source

cases = []
for i, body in enumerate(["[Build](https://example.test/manual)", "https://example.test/manual",
                          "[Build][manual]\n\n[manual]: https://example.test/manual"]):
    raw = body+"\n\nTail"
    cases.append((f"direct{i}", [raw], ["menu 59", f"writing-select {len(raw)} {len(raw)}",
        "at "+("https" if i == 1 else "Build"), "command-click",
        "clipboard-is open https://example.test/manual", source(raw)]))

for i, path in enumerate(["?q=1&copy;2", "?q=1&copy;2&amp;3", "releases/a(b", "a)b", "Foo_(bar)",
                          "a(b(c)", "a)b(c", "<tag>", "a(b<c>", r"path\file", r"a\)b",
                          '?a=[x]&b={{y}}', 'a"b\'c', 'a*b_c~d`e', '#frag(ment', 'a\\', '(((',
                          "?q=1&#169;2&#xA9;"]):
    url = "https://example.test/"+path
    raw = "Tail\n\nBuild notes"
    cases.append((f"paste{i}", [raw], ["menu 59", "writing-select 6 17", "private-paste "+url,
        "menu 12", "writing-select 0 0", "at Build", "command-click", "clipboard-is open "+url,
        "menu 54", source(raw)]))
raw = "See [`code`](https://x.test), https://y.test/a and a note[^1].\n\n    indented\n\n" + "Filler.\n\n"*30 + "[^1]: The note.\n\nEnd"
note = raw.rindex("[^1]")+4
ref = raw.index("[^1]")+4
cases.append(("notes", [raw], ["size 900 550", "menu 59", f"writing-select {raw.index('Filler')} {raw.index('Filler')}",
    "at code", "command-click", "clipboard-is open https://x.test", "at https", "command-click",
    "clipboard-is open https://y.test/a", "note-target reference", "command-click", f"carets {note},{note}",
    "at The", "note-target return", "command-click", f"carets {ref},{ref}", "at code", source(raw)]))
cases.append(("local", ["[Peer](local-1.md#harbor)\n\nEnd", "# Harbor\n\nAcross"],
    ["menu 59", "writing-select 26 26", "at Peer", "command-click", "at Across", "menu 51", "in-read",
     "menu 188", "carets 26,26", source("[Peer](local-1.md#harbor)\n\nEnd")]))
prove(cases)
