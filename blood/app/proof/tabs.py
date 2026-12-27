"""Exercise the inactive window, its tab bar, menus, text client and journal."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    def run(script, restore=False):
        steps = root/"steps"
        steps.write_text(script)
        result = subprocess.run([sys.argv[1],"--window-drive",steps],timeout=10,
            env=dict(env,SIMPLEMD_BLOOD_RESTORE="1" if restore else ""),text=True,capture_output=True)
        if result.returncode:
            (Path(sys.argv[1]).parent/"tabs-error.log").write_text(result.stderr)
            print(result.stderr)
            sys.exit(1)
    a,b,c = [root/p for p in ("A/note.md","B/note.md","third.md")]
    for p,s in zip((a,b,c),("one","two","three")):
        p.parent.mkdir(exist_ok=True)
        p.write_text(s)
    run(f"""open {a}
tabs count 1
menu 51
mark 日本
open {b}
shown {b}
tabs windows 1
tabs ax 1
tabs name note.md — A
tabs name note.md — B
menu 51
editor-value two
commit Bee
tabs edited 1
cmd 1
shown {a}
editor-value 日本one
cmd s
cmd 9
shown {b}
editor-value Beetwo
cmd z
editor-value two
cmd s
key 9 8
shown {a}
key 9 10
shown {b}
cmd {{
shown {a}
cmd }}
shown {b}
tabs press 0
shown {a}
tabs drag 1
tabs ax 1
tabs out
tabs windows 2
shown {a}
editor-value 日本one
menu 105
tabs windows 1
tabs count 2
shown {a}
menu 104
tabs windows 2
shown {a}
menu 105
open {c}
shown {c}
tabs menu third.md
tabs press 0
tabs menu third.md
shown {c}
cmd w
tabs count 2
cmd T
shown {c}
tabs middle
tabs count 2
tabs plus
tabs count 3
tabs edited 0
tabs hover
tabs count 2
cmd t
tabs count 3
tabs close 2
tabs count 2
open {a}
shown {a}
tabs count 2
cmd q
quit?
""",True)
    assert a.read_text()=="日本one" and b.read_text()=="two" and c.read_text()=="three"
    run(f"""tabs count 2
shown {a}
menu 51
editor-value 日本one
close
cmd q
quit?
""",True)
    notes = [root/f"{i}.md" for i in range(12)]
    for note in notes: note.write_bytes(b"line\r\n")
    steps = "".join(f"open {p}\nshown {p}\n" for p in notes)
    steps += "cmd 1\ntabs scroll\n"
    for i in range(9):
        steps += f"cmd {i+1}\nshown {notes[i if i<8 else -1]}\n"
    for theme in (24,25):
        for family in range(26,30):
            steps += f"menu {theme}\nmenu {family}\ntabs ax 11\n"
    run(steps+f"""menu 104
open {c}
tabs count 2
tabs into
shown {c}
tabs count 12
tabs windows 2
menu 105
tabs windows 1
tabs count 13
cmd q
quit?""")
    assert all(p.read_bytes()==b"line\r\n" for p in notes)
    run(f"""finder {a}
tabs prefer 0
finder {b}
tabs windows 2
tabs prefer 1
finder {c}
tabs windows 2
tabs count 2
shown {c}
cmd w
recent third.md
shown {c}
cmd q
quit?
""")
    conflict = root/"draft.md"
    conflict.write_bytes(b"before")
    ready = root/"ready.png"
    steps = root/"steps"
    steps.write_text(f"""open {b}
open {conflict}
menu 51
commit Mine
cmd 1
shown {b}
shot {ready}
pause
pause
hidden-conflict {conflict}
cmd 2
editor-value Minebefore
cmd s
cmd q
editor-value Minebefore
""")
    with subprocess.Popen([sys.argv[1],"--window-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as child:
        try:
            end = time.monotonic()+8
            while not ready.exists() and child.poll() is None and time.monotonic()<end:
                time.sleep(.002)
            conflict.write_bytes(b"outside")
            log = child.communicate(timeout=6)[1]
            if child.returncode:
                print(log)
                sys.exit(1)
        finally:
            if child.poll() is None: child.kill()
    assert conflict.read_bytes()==b"outside" and list((root/".drafts").glob("*.smd"))
