"""Hold changes across a hidden tab and do not close on a failed save."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()


def drive(root, steps, change):
    profile = root/"home"
    profile.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_HOME=str(profile))
    script = root/"steps"
    script.write_text(steps.replace("@",str(root)))
    with subprocess.Popen([exe,"--headless-drive",script],env=env,stderr=subprocess.PIPE,text=True) as app:
        try:
            lines = []
            for line in app.stderr:
                lines.append(line)
                if line.startswith("windows "):
                    change(root/"note.md")
                    break
            log = "".join(lines)+app.communicate(timeout=12)[1]
            assert app.returncode == 0, log
            return log
        finally:
            if app.poll() is None:
                app.kill()


for action in ["keep","accept","missing","folder","permission"]:
    with tempfile.TemporaryDirectory(dir=exe.parent) as temp:
        root = Path(temp)
        path = root/"note.md"
        path.write_bytes(b"base")
        (root/"other.md").write_text("other")
        if action in ("keep","accept"):
            def replace(note):
                incoming = root/"incoming"
                incoming.write_bytes(b"outside")
                incoming.replace(note)
            log = drive(root,"""open @/note.md
menu 51
type aLongPendingEdit
open @/other.md
say
"""+"say\n"*9+"""open @/note.md
say
menu 52
say
menu """+("60" if action=="keep" else "61")+"""
say
menu 7
quit?
""",replace)
            assert "Choose which version" in log,log
            assert path.read_bytes()==(b"aLongPendingEditbase" if action=="keep" else b"outside")
        else:
            def change(note):
                if action=="permission":
                    note.chmod(0o400)
                else:
                    (root/"moved.md").write_bytes(note.read_bytes())
                    note.unlink()
                    if action=="folder":
                        note.mkdir()
            try:
                log = drive(root,"""open @/note.md
menu 51
type aLongPendingEdit
say
menu 4
menu 52
menu 7
say
"""+("menu 119\nmenu 7\nquit?\n" if action=="missing" else ""),change)
                expected = {"permission":"read-only","missing":"moved or deleted","folder":"folder or another"}[action]
                # The change can also land in the middle of the save itself. That save must stop too.
                assert expected in log or (action!="permission" and "changed during saving" in log),log
                if action=="missing":
                    assert path.read_bytes()==b"aLongPendingEditbase"
                if action=="permission":
                    assert path.read_bytes()==b"base"
                else:
                    assert (root/"moved.md").read_bytes()==b"base"
            finally:
                if action=="permission" and path.exists():
                    path.chmod(0o600)
        drafts = list((root/".drafts").glob("*.smd"))
        assert len(drafts)==int(action in ("folder","permission")),(action,drafts)
        print(action,"passed",flush=True)
