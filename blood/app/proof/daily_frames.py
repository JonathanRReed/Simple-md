"""Check submitted Live text runs and the caret position after hitting fenced code."""
from drive_cases import prove, source

raw = "".join(f"## Section {i}\n\nSome **bold** text and a [link](https://x.test/{i}) here.\n\n"
              for i in range(900))
target = raw.index("## Section 600")
cases = [
    ("outline", ["# North\n\n## Bay"], ["menu 59", "menu 34", "to 500 100", "click", "writing-select 2 7",
        "outline-edit South", "outline-labels North|Bay", "reader-idle", "outline-labels South|Bay",
        source("# South\n\n## Bay")]),
    ("switch", [raw], ["menu 51", f"writing-select {target} {target}", "first-live 59 Section 600"]),
    ("return", [raw, "Peer"], ["menu 59", f"writing-select {target} {target}", "open {1}",
                              "first-live 188 Section 600"]),
]
for i, prefix in enumerate(["", "> ", "  "]):
    code = "\n".join(prefix+f"const line{n} = {n};" for n in range(60))
    doc = "Intro.\n\n"+"Filler paragraph.\n\n"*12+prefix+"```js\n"+code+"\n"+prefix+"```\n\nEnd"
    start = doc.index("line40")
    cases.append((f"code{i}", [doc], ["size 900 540", "menu 59", f"writing-select {start} {start}",
        "at line40", "click", "caret-on-row", f"carets {start+1},{start+1}", source(doc)]))
note = "See note[^1].\n\n```md\n[^1]: fake inside fence\n```\n\n[^1]: real footnote.\n\nEnd"
check = "live-fence [^1]: fake inside fence"
a = note.index("fake")+1
b = note.index("fence")+len("fence")
target = note.rindex("[^1]")+4
cases.append(("drag", [note], ["menu 59", f"writing-select {len(note)} {len(note)}", check,
    "at fake", "drag fence", f"carets {a},{b}", check, "note-target reference", "command-click",
    f"carets {target},{target}", source(note)]))
prove(cases)
