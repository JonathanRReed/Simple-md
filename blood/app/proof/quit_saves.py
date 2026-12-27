"""Quit two windows with same-named documents and lost write access in the first."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
for retry in (False, True):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)
        for folder in ["east","west","home"]:
            (root/folder).mkdir()
        (root/"home/config").write_text("open-in = window\nautosave = false\n")
        east,west = [root/name/"note.md" for name in ("east","west")]
        east.write_text("east")
        west.write_text("west")
        steps = root/"steps"
        commands = f"""open {east}
menu 51
commit A
open {west}
menu 51
commit B
state
pause
pause
panel save save cancel
cmd q
editor-value Aeast
panel retry
cmd q
editor-value Aeast
state
pause
pause
"""
        commands += "menu 4\ncmd s\n" if retry else f"panel copy {root}/copy.md\ncmd q\npause\n"
        steps.write_text(commands+"cmd q\nquit?\n")
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
        with subprocess.Popen([exe,"--window-drive",steps],env=env,text=True,stderr=subprocess.PIPE) as child:
            try:
                output = []
                for line in child.stderr:
                    output.append(line)
                    if line.startswith("windows 2 "):
                        east.chmod(0o400)
                    if line.startswith("windows 1 ") and retry:
                        east.chmod(0o600)
                assert child.wait(timeout=10)==0,(retry,output)
            finally:
                if child.poll() is None:
                    child.kill()
        assert west.read_bytes()==b"Bwest"
        assert east.read_bytes()==(b"Aeast" if retry else b"east")
        if not retry: assert (root/"copy.md").read_bytes()==b"Aeast"
        assert not list((root/".drafts").glob("*.smd"))
