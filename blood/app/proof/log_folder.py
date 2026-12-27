"""The recovery folder has the wrong rights. Say so at start, and still let saved text close.

Usage: log_folder.py APP [hidden] [quit]
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
for case in sys.argv[2:] or ("hidden", "quit"):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp).resolve()
        (root/"home").mkdir()
        (root/"home/config").write_text("autosave = false\n")
        note, logs = root/"note.md", root/".drafts"
        note.write_text("base\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))

        def run(steps, act=None, kill=False):
            (root/"steps").write_text(steps)
            with subprocess.Popen([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE, text=True) as child:
                out = []
                for line in child.stderr:
                    out.append(line)
                    if line.startswith("windows "):
                        if kill:
                            child.kill()
                            break
                        if act:
                            act()
                            act = None
                            (root/".writer-done").touch()
                child.wait(timeout=30)
            return "".join(out)

        if case == "hidden":
            run(f"open {note}\nmenu 51\ntype unsaved\nsay\n", kill=True)
            assert len(list(logs.glob("*.smd"))) == 1
            logs.chmod(0o755)
            out = run("say\nsource-bytes unsavedbase␊\n")
            print(out)
            assert "FAILED" not in out, "the draft did not come back"
            assert logs.stat().st_mode & 0o777 == 0o700
            logs.chmod(0)
            try:
                out = run("say\n")
            finally:
                logs.chmod(0o700)
            print(out)
            assert "recovery folder" in out, "the drafts can't be read and the app says nothing"
        else:
            def deny():
                for log in logs.glob("*.smd"):
                    log.unlink()
                subprocess.run(["chmod", "+a", "everyone deny add_file", logs], check=True)
            out = run(f"open {note}\nmenu 51\nsay\nwait-for-writer\ntype X\nmenu 52\nsay\nmenu 7\nsay\nquit?\n", deny)
            print(note.read_bytes(), out)
            subprocess.run(["chmod", "-N", logs], check=True)
            assert note.read_bytes() == b"Xbase\n"
            assert "FAILED quit?" not in out, "the text is saved but the app refuses to quit"
