"""Run with tools/proofs APP saving.py. All writes are in a disposable editing folder."""
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()


def drive(root, script, change=None):
    profile = root/"settings"
    profile.mkdir(exist_ok=True)
    steps = root/"steps"
    steps.write_text(script.replace("@",str(root)))
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    with subprocess.Popen([exe,"--window-drive",steps],env=env,text=True,
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as app:
        try:
            lines = []
            if change:
                for line in app.stdout:
                    lines.append(line)
                    if line.startswith("windows "):
                        change(root/"note.md")
                        break
            log = "".join(lines)+app.communicate(timeout=12)[0]
            if app.returncode:
                (exe.parents[3]/"saving-failure.log").write_text(script+"\n"+log)
            assert app.returncode == 0, repr(log[:1200])
            return log
        finally:
            if app.poll() is None:
                app.kill()


def failed_save_as(root):
    (root/"note.md").write_text("original")
    (root/"other.md").write_text("untouched")
    log = drive(root,"""open @/note.md
menu 51
commit x
panel @/other.md
menu 53
menu 4
pause
pause
cmd q
editor-value xoriginal
state
panel @/new.md
menu 53
cmd q
quit?
""")
    assert "name is taken" in log, log
    assert (root/"note.md").read_bytes()==b"original"
    assert (root/"other.md").read_bytes()==b"untouched"
    assert (root/"new.md").read_bytes()==b"xoriginal"


def permission(root):
    path = root/"note.md"
    path.write_text("original")
    log = drive(root,"""open @/note.md
menu 51
commit LongPendingEdit
state
pause
menu 4
close
editor-value LongPendingEditoriginal
state
panel copy @/new.md
cmd q
pause
cmd q
quit?
""",lambda p:p.chmod(0o400))
    assert "read-only" in log, log
    assert path.read_text()=="original"
    assert (root/"new.md").read_text()=="LongPendingEditoriginal"


def missing(root):
    path = root/"note.md"
    path.write_bytes(b"\xef\xbb\xbfnote\r\nlast")
    drive(root,"""open @/note.md
menu 51
commit mine
state
pause
menu 4
panel retry
close
pause
cmd q
quit?
""",lambda p:p.unlink())
    assert path.read_bytes()==b"\xef\xbb\xbfmine"+b"note\r\nlast"


def locked(root):
    path = root/"note.md"
    raw = b"\xef\xbb\xbf# note\r\n\nlast"
    path.write_bytes(raw)
    log = drive(root,"""open @/note.md
menu 44
state
pause
menu 4
state
panel copy @/safe.md
close
pause
menu 119
pause
menu 4
state
cmd q
quit?
""",lambda p:p.unlink())
    assert "missing true" in log and log.count("review locked true")==3,log
    assert path.read_bytes()==raw and (root/"safe.md").read_bytes()==raw


def conflict(root):
    path = root/"note.md"
    path.write_text("base")
    (root/"other.md").write_text("other")
    log = drive(root,"""open @/note.md
menu 51
commit edited
open @/other.md
state
pause
pause
open @/note.md
menu 4
state
menu 52
editor-value editedbase
menu 83
resize {550, 590}
menu 83
panel @/both.md
menu 53
cmd q
quit?
""",lambda p:p.write_text("incoming"))
    assert "Compare Versions" in log, log
    for stacked in [0,1]:
        assert f"compare Difference 1 of 1 stacked {stacked}" in log,log
    assert path.read_text()=="incoming" and (root/"both.md").read_text()=="editedbase"


def revert(root):
    path = root/"note.md"
    path.write_text("base")
    drive(root,"""open @/note.md
menu 51
commit edited
panel cancel
menu 120
editor-value editedbase
panel discard
menu 120
editor-value base
cmd z
editor-value editedbase
cmd s
cmd q
quit?
""")
    assert path.read_text()=="editedbase"


def rename(root):
    path = root/"note.md"
    path.write_bytes(b"note")
    drive(root,"""open @/note.md
menu 51
commit mine
approved-panel save @/Note.md
menu 75
cmd z
editor-value note
cmd s
cmd q
quit?
""")
    assert "Note.md" in os.listdir(root) and "note.md" not in os.listdir(root)
    assert (root/"Note.md").read_bytes()==b"note"


def move_position(root):
    path = root/"note.md"
    raw = "".join(f"Passage {i}\n\n" for i in range(300)).encode()
    path.write_bytes(raw)
    log = drive(root,"""open @/note.md
scroll -830
state
panel @/renamed.md
menu 75
state
cmd q
quit?
""")
    places = re.findall(r"place (\d+) ([-.0-9]+) size",log)
    assert len(places)==2 and int(places[0][0])>0 and places[0]==places[1],places
    assert (root/"renamed.md").read_bytes()==raw and not path.exists()


def pinned_move(root):
    before = root/"note.md"
    (root/"sub").mkdir()
    target = root/"sub/renamed.md"
    raw = b"[notes](relative.md)\r\nlast  "
    before.write_bytes(raw)
    log = drive(root,"""open @/note.md
menu 39
menu 51
panel @/sub/renamed.md
menu 75
state
cmd q
quit?
""")
    pins = [line for line in (root/"settings/state").read_text().splitlines() if line.startswith("pin = ")]
    assert pins == [f"pin = {target}"],pins
    assert not before.exists() and target.read_bytes()==raw
    assert "Check relative links" in log,log


def malformed(root):
    path = root/"note.md"
    path.write_bytes(b"a\xffb")
    log = drive(root,"""open @/note.md
menu 51
state
cmd q
quit?
""")
    assert "not UTF-8" in log and path.read_bytes()==b"a\xffb",log


def readonly(root):
    path = root/"note.md"
    path.write_text("base")
    path.chmod(0o400)
    log = drive(root,"""open @/note.md
menu 51
state
panel @/safe.md
menu 53
cmd q
quit?
""")
    assert "read-only" in log,log
    assert path.read_bytes()==(root/"safe.md").read_bytes()==b"base"


for case in (failed_save_as,permission,missing,locked,conflict,revert,rename,readonly,malformed,pinned_move,move_position):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        print(case.__name__,flush=True)
        case(Path(tmp))
        assert not list((Path(tmp)/".drafts").glob("draft-*.smd")),case
