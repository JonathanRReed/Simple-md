"""Use tools/proofs to check native shortcut dispatch on generated text."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    note = root/"Harbor.md"
    body = "Across the lake. "*60
    note.write_text(body)
    tasks = root/"Tasks.md"
    original = "- [ ] Parent\n  - [ ] Child\n  - [ ] Next"
    tasks.write_text(original)
    steps = root/"steps"
    steps.write_text(f"""open {note}
cmd P
type Outline
choices Outline
hints ⌥⇧⌘O
key 27 0
in-read
cmd-option 1
live-wrapped
cmd-option 2
divider 50
cmd-option 0
in-read
cmd-option 3
layout-options 1 0
cmd e
in-read
cmd =
typography 19 1.2
cmd -
typography 19 1
open {tasks}
at Child
drag Next
cmd l
in-read
source-bytes - [ ] Parent␊  - [x] Child␊  - [ ] Next
at Next
click
cmd l
source-bytes - [ ] Parent␊  - [x] Child␊  - [x] Next
at Parent
click
cmd l
source-bytes - [x] Parent␊  - [x] Child␊  - [x] Next
menu 51
menu 54
menu 54
menu 54
source-bytes - [ ] Parent␊  - [ ] Child␊  - [ ] Next
cmd q
quit?
""")
    result = subprocess.run([sys.argv[1], "--window-drive", steps], capture_output=True, text=True, timeout=20,
                   env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    if result.returncode: sys.exit(result.stderr)
    assert note.read_text() == body and tasks.read_text() == original
