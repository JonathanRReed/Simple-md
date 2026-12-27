"""A recovery draft whose tab could not start must not take over the next opened file.

Run under mac-slot with an app executable. Disposable folders only.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()


def run(root, steps, writer=None, kill=False):
    script = root/"steps"
    script.write_text(steps.replace("@", str(root)))
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    (root/".writer-done").unlink(missing_ok=True)
    with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True) as child:
        try:
            out = []
            for line in child.stderr:
                out.append(line)
                if line.startswith("windows "):
                    if kill:
                        child.kill()
                        break
                    if writer:
                        writer()
                        writer = None
                        (root/".writer-done").touch()
            child.wait(timeout=20)
            return "".join(out)
        finally:
            if child.poll() is None:
                child.kill()


with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp).resolve()
    (root/"home").mkdir()
    (root/"home/config").write_text("autosave = false\n")
    first, second = root/"first.md", root/"second.md"
    first.write_text("alpha\n")
    second.write_text("bravo\n")
    run(root, "open @/first.md\nmenu 51\ntype unsaved\nsay\n", kill=True)
    logs = root/".drafts"
    assert len(list(logs.glob("*.smd"))) == 1
    # The draft folder refuses new files for a moment, so the draft's tab cannot start.
    subprocess.run(["chmod", "+a", "everyone deny add_file", logs], check=True)
    allow = lambda: subprocess.run(["chmod", "-N", logs], check=True)
    out = run(root, "say\nwait-for-writer\nopen @/second.md\nsay\nmenu 51\nsay\n"
                    "source-bytes bravo␊\ntype X\nsource-bytes Xbravo␊\n", allow)
    print(out)
    assert "FAILED" not in out, "the opened file was replaced by the recovery draft"
