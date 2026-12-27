"""Headless checks on disposable inputs. Run under mac-slot with an app executable."""
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import time

exe = Path(sys.argv[1]).resolve()


def drive(root, steps, writer=None, kill=False):
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"),
               SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    script = root/"steps"
    script.write_text(steps.replace("@", str(root)))
    with subprocess.Popen([exe, "--headless-drive", script], env=env,
                          stderr=subprocess.PIPE) as child:
        try:
            if kill:
                for line in child.stderr:
                    if line.startswith(b"windows "):
                        child.kill()
                        break
            if writer:
                for line in child.stderr:
                    if line.startswith(b"windows "):
                        writer(root)
                        (root/".writer-done").touch()
                        if "second-turn" in steps:
                            for reply in child.stderr:
                                if b"second-turn" in reply:
                                    (root/".writer-done").unlink(missing_ok=True)
                                    break
                            time.sleep(1.25)
                            (root/".writer-done").touch()
                        break
            out = child.communicate(timeout=15)[1]
            assert child.returncode == (-signal.SIGKILL if kill else 0), out
        finally:
            if child.poll() is None:
                child.kill()
    logs = list((root/".drafts").glob("draft-*.smd"))
    draft = subprocess.check_output([exe, "--journal-read"], env=env, timeout=8) if logs else None
    return out, draft


def different_note(root):
    note = root/"note.md"
    note.write_bytes(b"Title\nEast\n")
    def replace(r):
        note.rename(r/"moved.md")
        note.write_bytes(b"Title\nWest\n")
    log, draft = drive(root, "open @/note.md\nmenu 51\ntype confidential\nsay\nwait-for-writer\n" +
                       "private-paste second-turn\nsay\n" + "menu 117\n"*10 + "wait-for-writer\nmenu 117\nsay\n", replace)
    moved, old = (root/"moved.md").read_bytes(), note.read_bytes()
    print("moved", moved, "old", old, "draft", draft, log[-250:])
    assert old == b"Title\nWest\n" and b"confidential" in draft


def nul_paste(root):
    note = root/"note.md"
    note.write_bytes(b"before")
    log, draft = drive(root, "open @/note.md\nmenu 51\nprivate-paste x\0y\nmenu 12\nmenu 52\nsay\n")
    saved = note.read_bytes()
    reopened, after = drive(root, "open @/note.md\nmenu 51\nsay\n")
    print("disk", saved, "draft", draft, "reopen", reopened, "after", after)
    assert b"ready true" in reopened and saved == draft


def case_only(root):
    note = root/"note.md"
    note.write_bytes(b"abc")
    log, draft = drive(root, "open @/note.md\nmenu 51\ntype x\nsay\nwait-for-writer\n"+
                       "say\n"*10+"menu 117\nmenu 52\nsay\n", lambda r: note.rename(r/"Note.md"))
    saved = (root/"Note.md").read_bytes()
    print("disk", saved, "draft", draft, log[-300:])
    assert saved == draft == b"xabc" and b"/Note.md]" in log


def vim_undo(root, char="猫"):
    note = root/"note.md"
    original = b"a\nx\ry\r"
    note.write_bytes(original)
    _, draft = drive(root, f"""open @/note.md
menu 51
menu 167
vim-mode NORMAL
type o{char}
key 27 0
menu 54
source-bytes a␊x␍y␍
type ilater
key 27 0
source-bytes latera␊x␍y␍
say
wait-for-writer
""", kill=True)
    assert note.read_bytes() == original
    print("disk", original, "editor", b"later"+original, "draft", draft)
    drive(root, "source-bytes latera␊x␍y␍\n")
    assert draft == b"later"+original


def vim_ascii(root):
    vim_undo(root,"z")


if __name__ == "__main__":
    failures = []
    for case in (vim_undo, vim_ascii, different_note, nul_paste, case_only):
        with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
            root = Path(tmp)/"session-proof"
            root.mkdir(mode=0o700)
            try:
                case(root)
            except Exception as exc:
                failures.append((case.__name__, repr(exc)))
    assert not failures, failures
