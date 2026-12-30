"""A recovered note whose file is gone holds the only copy of its text. Closing its tab must ask."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()


def start(root, name, script, home):
    guard = root/name
    steps = root/f"{name}-steps"
    steps.write_text(script+"\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu")
    return subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE)


def crash(root, name, script, home):
    with start(root, name, script+"\nsay\n"*300, home) as child:
        for line in child.stderr:
            if line.startswith(b"windows "):
                child.kill()
                assert child.wait(timeout=5) == (1 if sys.platform == "win32" else -signal.SIGKILL)
                return
        raise AssertionError((child.wait(), script))


def run(root, name, script, home):
    with start(root, name, script, home) as child:
        err = child.communicate(timeout=25)[1].decode("utf-8", "replace")
    assert child.returncode == 0 and "FAILED" not in err, (name, child.returncode, err[-1500:])
    return err


failed = []
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    for autosave in ("true", "false"):
        # Without autosave a quit asks about every note with a name, so only autosave keeps the draft in silence.
        for answer in ("cancel", "discard", "save", "quit") if autosave == "true" else ("cancel", "discard", "save"):
            name = f"{answer}-{autosave}"
            guard = root/name
            guard.mkdir()
            home = root/f"{name}-home"
            home.mkdir()
            (home/"config").write_text("autosave = false\n")
            note = guard/"note.md"
            note.write_text("base")
            crash(root, name, f"open {note.as_posix()}\nmenu 51\ntype first", home)
            note.unlink()
            (home/"config").write_text(f"autosave = {autosave}\n")
            drafts = lambda: len(list((guard/".drafts").glob("draft-*.smd")))
            assert drafts() == 1
            shown = ["reader-idle", "source-bytes firstbase"]
            asked = "close-asked Save changes to \u201cnote.md\u201d?"
            script = {
                "cancel": shown+["close-choice cancel", "menu 101", "reader-idle", asked, "source-bytes firstbase"],
                "discard": shown+["close-choice discard", "menu 101", "reader-idle", asked],
                "save": shown+["close-choice save", f"panel {note.as_posix()}", "menu 101", "reader-idle", asked],
                "quit": shown+["menu 7", "quit?"],
            }[answer]
            try:
                run(root, name, "\n".join(script), home)
                want = 1 if answer in ("cancel", "quit") else 0
                assert drafts() == want, (name, drafts(), want)
                assert note.exists() == (answer == "save"), name
                if answer == "save": assert note.read_bytes() == b"firstbase", note.read_bytes()
            except AssertionError as e:
                failed.append(name)
                print(name, "failed:", e)
assert not failed, failed
print("A recovered note without a file asks before its tab closes, and a quit keeps its draft")
