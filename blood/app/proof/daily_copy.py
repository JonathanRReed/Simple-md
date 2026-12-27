"""Read the app's private plain, HTML and RTF pasteboard flavors."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Test.md"
    body = "Before **prefix *chosen and extra* suffix** after."
    linked = "First **words** [link][site]"
    raw = "# Heading\n\n"+body+"\n\n"+linked+"\n\n[site]: https://example.test\n"
    note.write_text(raw)
    simple = root/"Simple.md"
    simple.write_text("One **two**")
    steps = root/"steps"
    a = raw.index("chosen")
    b = raw.index("First")
    selected = "<article><p><em><strong>chosen </strong></em></p></article>"
    paragraph = '<article><p>First <strong>words</strong> <a rel="noreferrer" href="https://example.test">link</a></p></article>'
    whole = "<article><p>One <strong>two</strong></p></article>"
    actions = [f"open {note}", f"read-select {a} {a+7}", "invoke 122", "table-board "+selected,
        "invoke 121", "rich-board "+selected, "table-board chosen␠", "invoke 11", "clipboard-lines "+body+"␊",
        f"read-select {b} {b+len(linked)}", "invoke 121", "rich-board "+paragraph, "table-board First words link",
        "invoke 11", "clipboard-lines "+linked+"␊", f"open {simple}", "invoke 121", "rich-board "+whole,
        "table-board One two", "menu 51", "invoke 121", "rich-board "+whole, "table-board One two",
        "source-drag 4 11", "invoke 121", "rich-board <article><p><strong>two</strong></p></article>",
        "table-board two", f"open {note}", "menu 84", "preview-at chosen", "preview-drag extra", "invoke 121",
        "rich-board <article><p><em><strong>hosen and e</strong></em></p></article>", "table-board hosen and e",
        "invoke 11", "clipboard-lines "+body+"␊", "cmd q", "quit?"]
    steps.write_text("\n".join(actions))
    run = subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
        capture_output=True,text=True,timeout=20)
    if run.returncode: sys.exit(run.stderr)
    assert note.read_text()==raw and simple.read_text()=="One **two**"
print("Exact formatted selection, touched Markdown and whole document copies passed")
