"""Headless. Quit and kill with saved, refused, replaced and untitled documents open. One file under two names is one document."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
PAUSE = "say\n"*12


def play(root, steps, change=None, kill=False):
    (root/"home").mkdir(exist_ok=True)
    (root/"home/config").write_text("autosave = false\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    script = root/"steps"
    script.write_text(steps.replace("@", str(root))+"private-paste finished\nsay\nwait-for-writer\n")
    done = root/".writer-done"
    log = b""
    with subprocess.Popen([exe,"--headless-drive",script],env=env,stderr=subprocess.PIPE) as child:
        try:
            for line in child.stderr:
                log += line
                if b"copied [now" in line:
                    if change and not done.exists():
                        change()
                        done.touch()
                if b"copied [finished" in line:
                    if kill: child.kill()
                    done.touch()
                    break
            log += child.communicate(timeout=15)[1]
        finally:
            if child.poll() is None: child.kill()
    return log


def drafts(root):
    """Read each recovery draft by itself, the way a restart does."""
    found = []
    for log in (root/".drafts").glob("draft-*.smd"):
        with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
            alone = Path(tmp)/"session-proof"
            (alone/".drafts").mkdir(parents=True,mode=0o700)
            alone.chmod(0o700)
            (alone/".drafts").chmod(0o700)
            shutil.copy2(log,alone/".drafts"/log.name)
            found.append(subprocess.check_output([exe,"--journal-read"],timeout=8,
                         env=dict(os.environ,SIMPLEMD_BLOOD_EDIT_ONLY=str(alone),SIMPLEMD_BLOOD_HOME=str(alone/"home"))))
    return found


def room(tmp):
    root = Path(tmp).resolve()/"session-proof"
    root.mkdir(mode=0o700)
    return root


for kill in (False,True):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = room(tmp)
        good,refused,swapped = [root/n for n in ("good.md","refused.md","swapped.md")]
        good.write_text("good\n")
        refused.write_text("refused\n")
        swapped.write_text("Title\nEast\n")
        def change():
            refused.chmod(0o400)
            swapped.rename(root/"moved.md")
            swapped.write_text("Title\nWest\n")
        log = play(root,"open @/good.md\nmenu 51\ntype A1-\nopen @/refused.md\nmenu 51\ntype B2-\n"
                   "open @/swapped.md\nmenu 51\ntype C3-\nmenu 3\nmenu 51\ntype D4 untitled\nprivate-paste now\nsay\nwait-for-writer\n"
                   +PAUSE+
                   "open @/good.md\nmenu 52\n"+PAUSE+"open @/refused.md\nmenu 52\n"+PAUSE+
                   "open @/swapped.md\nmenu 117\n"+PAUSE+"menu 52\n"+PAUSE+"menu 7\n"+PAUSE+"menu 7\n"+PAUSE,change,kill)
        left = drafts(root)
        print("kill",kill,"drafts",sorted(left),flush=True)
        assert good.read_text() == "A1-good\n", log[-900:]
        assert refused.read_text() == "refused\n" and swapped.read_text() == "Title\nWest\n"
        assert (root/"moved.md").read_text() == "Title\nEast\n"
        for text in (b"B2-refused\n",b"C3-Title\nEast\n",b"D4 untitled"):
            assert text in left,(text,log[-900:])
        assert b"windows 3 " in log, "quitting must not close documents with unsaved text"
        assert not list(root.glob("simplemd-*")),list(root.iterdir())

for apart in (True,False):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = room(tmp)
        note = root/"note.md"
        note.write_text("one\ntwo\nthree\nfour\n")
        end = "key 63233 1\n" if apart else ""
        play(root,"open @/note.md\nmenu 51\ntype first-\nopen @/NOTE.md\nmenu 51\n"+end+"type last\n"
             "menu 52\n"+PAUSE+"open @/note.md\nmenu 117\n"+PAUSE+"menu 52\n"+PAUSE+"open @/NOTE.md\nmenu 117\n"+PAUSE+"menu 7\n"+PAUSE)
        left,text = drafts(root),note.read_text()
        print("apart",apart,"file",repr(text),"drafts",left,flush=True)
        if apart: assert text == "first-one\ntwo\nthree\nfour\nlast"
        else: assert text == "first-lastone\ntwo\nthree\nfour\n"
        assert not left

# After an atomic save swaps in a new inode, opening the same file via a case variant,
# symlink, or Unicode NFC/NFD variant must still deduplicate to the existing editor tab.
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = room(tmp)
    note = root/"note.md"
    note.write_text("one\n")
    alias = root/"alias.md"
    os.symlink(note, alias)
    log = play(root, "open @/note.md\nmenu 51\ntype first-\nmenu 52\n"+PAUSE+
               "open @/NOTE.md\nsay\nopen @/alias.md\nsay\ntype second-\nmenu 52\n"+PAUSE+
               "menu 7\n"+PAUSE)
    assert b"windows 2 " not in log, log[-900:]
    assert note.read_text() == "first-second-one\n", (note.read_text(), log[-900:])
    assert not drafts(root)

with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = room(tmp)
    nfc = root/"caf\u00e9.md"
    nfd = root/"cafe\u0301.md"
    nfc.write_text("base\n")
    log = play(root, f"open {nfc}\nmenu 51\ntype a-\nmenu 52\n"+PAUSE+
               f"open {nfd}\nsay\ntype b-\nmenu 52\n"+PAUSE+"menu 7\n"+PAUSE)
    assert b"windows 2 " not in log, log[-900:]
    assert nfc.read_text() == "a-b-base\n", (nfc.read_text(), log[-900:])
    assert not drafts(root)

# Hard links must NOT join into one tab: they are distinct directory entries.
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = room(tmp)
    a = root/"hard_a.md"
    b = root/"hard_b.md"
    a.write_text("shared-hard-link\n")
    os.link(a, b)
    log = play(root, f"open {a}\nsay\nopen {b}\nsay\nmenu 7\nmenu 7\n")
    assert b"windows 2 file hard_b.md" in log, log[-900:]

# A note replaced by another program (old inode moved to old.md, new inode at note.md)
# must NOT collapse old.md into note.md's tab even while note.md is dirty in conflict.
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = room(tmp)
    note = root/"note.md"
    old_copy = root/"old.md"
    note.write_text("before\n")
    def replace_and_keep_old():
        note.rename(old_copy)
        note.write_text("brand new replacement\n")
    log = play(root, f"open {note}\nmenu 51\ntype dirty-\nprivate-paste now\nsay\nwait-for-writer\n"
               + PAUSE + f"open {old_copy}\nsay\n", replace_and_keep_old)
    assert b"windows 2 file old.md" in log, log[-900:]
    assert old_copy.read_text() == "before\n"
    assert note.read_text() == "brand new replacement\n"

# A missing note (moved to a hidden backup name that watch does not follow, leaving orig missing)
# must NOT join when opening that hidden file even though it keeps the exact original inode.
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = room(tmp)
    orig = root/"orig.md"
    hidden = root/".backup.md"
    orig.write_text("hello\n")
    def hide_orig():
        orig.rename(hidden)
    log = play(root, f"open {orig}\nmenu 51\ntype edit-\nprivate-paste now\nsay\nwait-for-writer\n"
               + PAUSE + f"open {hidden}\nsay\n", hide_orig)
    assert b"windows 2 file .backup.md" in log, log[-900:]

with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = room(tmp)
    orig = root/"orig.md"
    saved_as = root/"copy.md"
    orig.write_text("start\n")
    log = play(root, f"open {orig}\nmenu 51\ntype new-\npanel {saved_as}\nmenu 53\n"
               + PAUSE + f"open {orig}\nsay\nmenu 7\nmenu 7\n")
    assert b"windows 2 file orig.md" in log, log[-900:]
    assert orig.read_text() == "start\n"
    assert saved_as.read_text() == "new-start\n"

print("mixed quit and shared file passed")
