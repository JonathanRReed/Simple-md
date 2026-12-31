"""Inspect native writing command availability without invoking disabled items."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
writing = {62:"Bold",63:"Italic",64:"Link",65:"Heading 1",66:"Code Block",68:"Insert Table",
           69:"Format Table",72:"Paste as Markdown",73:"Insert Image…",99:"Toggle Comment",
           130:"Add Row Above",135:"Delete Column",144:"Strikethrough",145:"Inline Code",146:"Body",
           153:"Bulleted List",154:"Numbered List",155:"Task List",156:"Block Quote",157:"Horizontal Rule",
           158:"Insert Footnote"}


def check(active, tasks, fold, in_table=False):
    def enabled(tag):
        return active if in_table or tag not in (69,130,135) else 0
    return [*[f"menu-check {tag} {enabled(tag)} 0 0 {label}" for tag,label in writing.items()],
            f"menu-check 67 {tasks} 0 0 Toggle Task", f"menu-check 95 {fold} 0 0 Fold"]


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Note.md"
    raw = "# Chapter\n\n- [ ] North"
    note.write_text(raw)
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    appearance=[]
    for tag in (24,25,23):
        appearance.append(f"invoke {tag}")
        for other,label in [(23,"Match System"),(24,"Light"),(25,"Dark")]:
            appearance.append(f"menu-check {other} 1 0 {int(other==tag)} {label}")
    steps = root/"steps"
    steps.write_text("\n".join([f"open {note}", *appearance, "cmd ,", "section General", "settings-key 53", *check(0,1,1), "menu-check 98 1 0 0 Check Local Links",
        "menu-check 331 1 0 0 Get the Latest Version", "menu-check 332 1 0 0 Licenses",
        "invoke 39", "menu-check 39 1 0 1 Unpin Tab", "invoke 39", "menu-check 39 1 0 0 Pin Tab",
        "menu 59", *check(1,1,0), "menu 84", *check(1,1,1), "menu 51", *check(1,1,1),
        "invoke 68", *check(1,1,1,True), "invoke 54", *check(1,1,1),
        "menu 50", "menu 44", "menu-check 44 1 0 1 Unlock Tab", *check(0,0,1),
        "menu-check 312 1 0 0 View Source", "invoke 312", "menu-check 312 1 0 1 View Source",
        *check(0,0,1), "invoke 95", "folded 1", "invoke 96", "folded 0",
        "invoke 187", "menu 44", "menu-check 312 0 1 0 View Source", "cmd q", "quit?"]))
    result = subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
        capture_output=True,text=True,timeout=18)
    if result.returncode: sys.exit(result.stderr)
    assert note.read_text()==raw
print("Native command state and dynamic labels passed")
