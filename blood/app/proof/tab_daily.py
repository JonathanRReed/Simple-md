"""Drive the inactive tab strip, menu key equivalents and private clipboard."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    notes = [root/f"{i}/Plans/Day/Crossing schedule.md" for i in range(10)]
    for i, path in enumerate(notes):
        path.parent.mkdir(parents=True)
        path.write_text(f"Note{i}\n\n"+"Across the lake.\n\n"*50)
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))

    def run(actions):
        steps.write_text("\n".join(actions+["cmd q", "quit?"]))
        r = subprocess.run([sys.argv[1], "--window-drive", steps], env=env, timeout=22,
                           text=True, capture_output=True)
        if r.returncode:
            sys.exit(r.stderr)

    a,b,c = notes[:3]
    run([f"open {a}", f"open {b}", "tabs geometry", "tabs tooltip",
         "tabs name Crossing schedule.md — 0/Plans/Day", "tabs name Crossing schedule.md — 1/Plans/Day",
         "cmd 1", "invoke 39", *[f"open {p}" for p in notes[2:]], "resize {740, 460}",
         "tabs ax 9", "tabs geometry", "tabs captions", "tabs pin", "cmd 1", "tabs press 1",
         "tabs scroll", "tabs pin", "menu 189", "key 63275 0", "key 13 0", "tabs geometry",
         *[action for i in range(1,10) for action in (f"cmd {i}", f"shown {notes[i-1 if i<9 else -1]}")],
         "cmd {", f"shown {notes[8]}", "cmd }", f"shown {notes[9]}", "cmd-shift \uf709", f"shown {notes[8]}",
         "cmd 2", "tabs middle 0", "tabs count 10", f"shown {b}", "cmd 1", "cmd w", "tabs count 10", f"shown {b}", "cmd 1", "invoke 192", "tabs count 9", "tabs middle 1", "tabs count 8",
         "cmd 1", f"shown {b}", "invoke 185", "tabs count 1"])
    run([f"open {a}", "invoke 39", "cmd w", "tabs count 1", f"shown {a}", "invoke 39",
         f"open {b}", "cmd 1", "tabs drag 1", "tabs ax 1", f"shown {a}",
         "tabs out", "tabs windows 2", f"shown {a}", "menu 105", "tabs windows 1", "tabs count 2",
         "cmd \\", "split 0 0", "cmd-option \uf703", "key 63233 0", "split 0 1",
         "cmd-option \uf703", "key 63233 0", "split 1 1", "menu 92", "split closed",
         "cmd J", "zen 1", "cmd P", "key 27 0", "zen 1"])
    run([f"open {a}", f"open {b}", "tabs context 117 0", f"shown {a}", f"table-board {a}",
         "cmd 2", "tabs context 39 0", "tabs pin", "cmd 2", "tabs context 192 0",
         "tabs count 1", f"shown {b}", "cmd t", "tabs context 117 1"])
    run([f"panel {c}", "cmd o", f"shown {c}", "zen 0", "menu 51", "source-drag 0 5", "cmd x", "table-board Note2",
         "carets 0,0", "cmd v", "carets 5,5", "cmd a", f"carets 0,{len(c.read_bytes())}",
         "cmd c", "table-board "+c.read_text().replace("\n",";"), "cmd z", "cmd z",
         "menu 50", "cmd P", "type Outline", "choices Outline", "hints ⌥⇧⌘O", "key 27 0",
         "cmd P", "type Toggle Task", "choices Toggle Task", "key 27 0",
         "cmd P", "type Outline", "key 13 0", "key 27 0", "in-read"])
