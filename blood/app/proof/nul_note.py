"""A note with NUL characters opens read-only, and nothing a person does writes it. Headless, on disposable notes.

  nul_note.py APP
"""
import concurrent.futures
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
RAW = b"# Harbor\n\n- [ ] Buy rope\n\nNorth\0shore and [a link](a.md).\n\n" + b"\0"*4096
GOOD = b"# Harbor\n\n- [ ] Buy rope\n\nNorth shore.\n"
MARK = "\ufffd"


def drive(root, raw, *steps, outside=()):
    """Plays steps on root/session-proof/note.md. Gives what the app said. `outside` are new bytes, one for each wait."""
    folder, home = root/"session-proof", root/"home"
    folder.mkdir()
    home.mkdir()
    (home/"config").write_text("autosave = true\nui-motion = off\n")
    note = folder/"note.md"
    note.write_bytes(raw)
    (root/"steps").write_text("\n".join(x.replace("@", str(folder)) for x in (f"open {note}", *steps))+"\n", encoding="utf-8")
    env = dict(os.environ, HOME=str(root), SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(folder), SIMPLEMD_BLOOD_DRAW="cpu")
    said, left = [], list(outside)
    with subprocess.Popen([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
        for line in child.stderr:
            said.append(line.rstrip())
            if line.startswith("status [") and left:
                new = folder/"new.tmp"
                new.write_bytes(left.pop(0))
                os.replace(new, note)
                (folder/f".writer-done{len(outside)-len(left)}").touch()
        code = child.wait(60)
    assert code == 0 and not left, (code, said)
    others = sorted(p.name for p in folder.iterdir() if p != note and not p.name.startswith(".writer") and (p.is_file() or any(p.iterdir())))
    return note.read_bytes(), others, "\n".join(said)


def shown(root):
    raw, others, said = drive(root, RAW, "at shore", "say-reads", "say-status")
    assert raw == RAW and not others, (raw[:80], others, said)
    assert MARK in said and "Read only" in said, said


def edits(root):
    # Every way into an editor, then words, Save, and what the menu does with them.
    steps = []
    for mode in (51, 59, 84):
        steps += [f"menu {mode}", "type x", "key 13 0", "menu 52", "reader-idle"]
    raw, others, said = drive(root, RAW, *steps, "at rope", "click 2", "type y", "menu 52", "reader-idle", "say-status")
    assert raw == RAW and not others, (raw[:80], others, said)


def copies(root):
    raw, others, said = drive(root, RAW, "panel @/copy.md", "menu 53", "reader-idle", "menu 52", "reader-idle")
    assert raw == RAW and not others, (raw[:80], others, said)


def task(root):
    # The box of a task can be ticked in the page itself.
    raw, others, said = drive(root, RAW, "press-task Buy rope", "reader-idle", "menu 52", "reader-idle")
    assert raw == RAW and not others, (raw[:80], others, said)


def comes_and_goes(root):
    # Another program leaves NULs behind and repairs them. The note can be edited again after that.
    raw, others, said = drive(root, GOOD, "say-reads", "say-status", "wait-for-writer 1", "reader-idle", "say-reads",
                              "menu 51", "type x", "menu 52", "menu 187", "say-status", "wait-for-writer 2", "reader-idle", "say-reads",
                              "menu 51", "writing-select 0 0", "type x", "menu 52", "reader-idle", outside=(RAW, GOOD))
    assert raw == b"x"+GOOD, (raw, said)
    reads = said.split("reads done")
    assert MARK not in reads[0] and MARK in reads[1] and MARK not in reads[2], said


def in_the_editor(root):
    # The words typed here stay, and the file of the other program stays as it left it.
    raw, others, said = drive(root, GOOD, "menu 51", "writing-select 0 0", "say-status", "wait-for-writer 1", "type x", "reader-idle", "menu 52", "reader-idle",
                              "source-bytes "+("x"+GOOD.decode()).replace("\n", "␊").replace(" ", "␠"), outside=(RAW,))
    assert raw == RAW, (raw, said)


CASES = dict(shown=shown, edits=edits, copies=copies, task=task, comes_and_goes=comes_and_goes, in_the_editor=in_the_editor)
def play(name):
    with tempfile.TemporaryDirectory() as tmp:
        try:
            CASES[name](Path(tmp).resolve())
            return f"PASS {name}"
        except AssertionError as e:
            return f"FAIL {name}: {str(e)[-900:]}"


with concurrent.futures.ThreadPoolExecutor(3) as pool:
    results = list(pool.map(play, sys.argv[2:] or CASES))
print("\n".join(results))
sys.exit(any(r.startswith("FAIL") for r in results))
