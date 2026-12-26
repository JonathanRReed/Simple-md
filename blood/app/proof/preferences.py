"""Use only through tools/proofs. Keep the profile and files under build."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ.get("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory(dir=Path.cwd()/"build") as tmp:
    root = Path(tmp)
    profile = root/"profile"
    profile.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    target = root/"dotfile"
    unknown = b'# private\r\nfuture = "keep # this"\r\n'
    target.write_bytes(unknown)
    link = profile/"config"
    link.symlink_to("../dotfile")
    for name in ("one", "two", "three"):
        (root/f"{name}.md").write_bytes(name.encode())

    def drive(text):
        steps = root/"steps"
        steps.write_text(text)
        subprocess.run([sys.argv[1],"--window-drive",steps],env=env,check=True,timeout=18)
        assert link.is_symlink() and target.read_bytes().startswith(unknown)

    drive(f"""open {root}/one.md
open {root}/two.md
reading-layout 0 168 58
cmd -
typography 19 0.9
cmd 0
typography 19 1
cmd P
type Reading Font: System
key 13 0
reading-layout 1 168 58
cmd P
type Reading Width: Wide
key 13 0
reading-layout 1 168 100
cmd P
type Reading Width: Narrow
key 13 0
reading-layout 1 168 48
cmd P
type Reading Font: Charter
key 13 0
cmd P
type Reading Width: Normal
key 13 0
reading-layout 0 168 58
cmd ,
setting 10 2
setting 11 95
setting 12 42
reading-layout 3 195 82
setting 13 1
setting 14 0
setting 15 0
setting 16 1
setting 3 1
typography 16 1
setting 3 0
typography 19 1
reading-layout 3 195 82
cmd P
type Files in This Folder
choices
key 27 0
cmd q
quit?
""")
    for line in ("reading-font-family = georgia","reading-line-height = 1.95","content-width = 82",
                 "open-in = window","folder-files = false","autosave = false","open-quickly-scope = everywhere"):
        assert line.encode()+b"\r\n" in target.read_bytes(), line
    drive(f"""open {root}/one.md
cmd ,
setting-is 10 2
setting-is 11 95
setting-is 12 42
setting-is 13 1
setting-is 14 0
setting-is 15 0
setting-is 16 1
reading-layout 3 195 82
menu 51
commit abcdefghijkl
open {root}/two.md
menu 51
commit abcdefghijkl
open {root}/three.md
menu 51
commit abcdefghijkl
""" + "pause\n"*8 + """panel save discard cancel
cmd q
editor-value abcdefghijklthree
panel discard
cmd q
quit?
""")
    assert (root/"one.md").read_bytes() == b"abcdefghijklone"
    for name in ("two","three"):
        assert (root/f"{name}.md").read_bytes() == name.encode()
    assert not list((root/".drafts").glob("draft-*.smd"))
