"""A vnode rename may move the edited note, but never a backup, symlink or new arrival."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
for case in ("rename", "move", "backup", "hidden", "replace", "reader"):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)
        old = root/"old.md"
        old.write_text("base")
        (root/"folder").mkdir()
        new = root/("folder/new.md" if case=="move" else "copy.bak.md" if case=="backup" else ".draft.md" if case=="hidden" else "new.md")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
        steps=root/"steps"
        edit = "menu 44\n" if case=="reader" else "menu 51\ntype x\n"
        steps.write_text(f"open {old}\n"+edit+"say\nwait-for-writer\nreader-idle\nmenu 117\nsay\nmenu 52\nsay\n"+("menu 7\nquit?\n" if case=="reader" else ""))
        with subprocess.Popen([exe,"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as child:
            try:
                for line in child.stderr:
                    if line.startswith("windows "):
                        old.rename(new)
                        if case=="replace":old.write_text("foreign")
                        (root/".writer-done").touch()
                        break
                out=child.communicate(timeout=12)[1]
                assert child.returncode==0,out
            finally:
                if child.poll() is None: child.kill()
        follows=case in ("rename","move","reader")
        want_path = str(new if follows else old).replace("\\", "/")
        assert f"copied [{want_path}]" in out.replace("\\", "/"), (case, want_path, out)
        assert new.read_text()==("xbase" if case in ("rename","move") else "base"),case
        if case=="replace": assert old.read_text()=="foreign"
        else: assert not old.exists()
        if case=="reader": assert "review locked true" in out
        print(case,"passed")
