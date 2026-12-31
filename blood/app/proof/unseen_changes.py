#!/usr/bin/env python3
"""Changes of a note that nobody tells the app about, and that it asks for nothing when they are told.

  unseen_changes.py APP

Headless, on disposable notes. A watcher is refused by no_watcher.c, on Windows by the rights of the
folder. On macOS the same file also makes a drive look like another computer's.
"""
import concurrent.futures
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
windows, mac = sys.platform == "win32", sys.platform == "darwin"
here = Path(__file__).resolve().parent


class Notes:
    def __init__(self, root, layer):
        self.root, self.layer = root, layer
        self.home, self.folder, self.ctl = root/"home", root/"notes", root/"ctl"
        for p in (self.home, self.folder, self.ctl):
            p.mkdir()
        (self.home/"config").write_text("autosave = false\n")
        self.note = self.folder/"note.md"
        self.write("base\n")

    def write(self, text, replace=False):
        to = self.folder/"o.tmp" if replace else self.note
        to.write_bytes(text.encode())
        # Windows refuses to replace a file that the app is just reading. Other programs try again too.
        end = time.monotonic() + 2
        while replace:
            try:
                os.replace(to, self.note)
                break
            except PermissionError:
                if not windows or time.monotonic() > end:
                    raise
                time.sleep(0.01)

    def refuse(self, on):
        if windows:
            how = ["/deny", "*S-1-1-0:(RD)"] if on else ["/remove:d", "*S-1-1-0"]
            subprocess.run(["icacls", self.folder, *how], check=True, stdout=subprocess.DEVNULL)
        elif on:
            (self.ctl/"refuse").touch()
        else:
            (self.ctl/"refuse").unlink()

    def play(self, *script):
        """Steps for the app. It waits for a function."""
        lines, acts, said = [], [], []
        for x in script:
            if callable(x):
                acts.append(x)
                lines += ["say-status", f"wait-for-writer {len(acts)}"]
            else:
                lines.append(x)
        steps = self.home/"steps"
        steps.write_text("\n".join(lines)+"\n", encoding="utf-8")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.home), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.root), SIMPLEMD_BLOOD_DRAW="cpu", UNSEEN=str(self.ctl))
        if self.layer:
            env["DYLD_INSERT_LIBRARIES" if mac else "LD_PRELOAD"] = str(self.layer)
        done = 0
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
            for line in child.stderr:
                said.append(line.rstrip())
                if line.startswith("status [") and done < len(acts):
                    acts[done]()
                    done += 1
                    (self.root/f".writer-done{done}").touch()
            code = child.wait(30)
        assert code == 0, (code, said)
        timers = [int(x) for x in re.findall(r"stayed, (\d+) timers", "\n".join(said))]
        return [x for x in said if x.startswith(("read ", "reads done"))], timers, said


def shown(reads):
    """What the page showed, one list for each `say-reads`."""
    out = [[]]
    for x in reads:
        if x == "reads done":
            out.append([])
        else:
            out[-1].append(x.split("[", 1)[1][:-1].replace("␊", "\n"))
    return out[:-1]


def idle(n):
    """On an ordinary disk no timer rings, for a note that is read or followed, and a change comes at once.
    In the editor only its caret blinks."""
    reads, timers, said = n.play(f"open {n.note}", "stay 2000", "say-reads", "stay 9000", "behind", "in-front", "stay 1000", lambda: n.write("new\n"), "stay 600", "say-reads",
                                 "menu 43", "stay 2000", "stay 9000", "menu 7", "quit?")
    # Windows itself says nothing while a writer keeps a followed file open.
    follow = 3 if windows else 0
    assert timers[1] == 0 and timers[2] == 0 and timers[5] <= follow, (timers, said)
    assert shown(reads)[1] == ["new\n"], said


def refused(n, replace):
    """No watcher starts. The note is looked at meanwhile, and once a watcher starts again it is enough."""
    n.refuse(True)
    reads, timers, said = n.play(f"open {n.note}", "stay 500", "say-reads", lambda: n.write("one\n", replace), "stay 4500", "say-reads", lambda: n.write("two\n", replace), "stay 4500", "say-reads",
                                 lambda: n.refuse(False), "stay 9000", lambda: n.write("three\n", replace), "stay 600", "say-reads", "stay 2000", "stay 9000", "menu 7", "quit?")
    assert [x[-1:] for x in shown(reads)] == [["base\n"], ["one\n"], ["two\n"], ["three\n"]], said
    assert timers[-1] == 0, (timers, said)


def folder(n):
    """The whole folder goes and comes back with another note in it."""
    def back():
        n.folder.mkdir()
        n.write("back\n")
    reads, _, said = n.play(f"open {n.note}", "stay 500", "say-reads", lambda: shutil.rmtree(n.folder),
                            "stay 1500", back, "stay 4500", "say-reads", "menu 7", "quit?")
    assert shown(reads)[1][-1:] == ["back\n"], said


def silent(n, act):
    """A drive of another computer. The visible note is looked at, and at once when its window gets the keyboard."""
    (n.ctl/"silent").touch()
    if act == "focus":
        reads, timers, said = n.play(f"open {n.note}", "stay 1000", "behind", "stay 4200", "say-reads", lambda: n.write("one\n"), "in-front", "stay 700", "say-reads", "menu 7", "quit?")
        assert shown(reads)[1] == ["one\n"], said
    elif act == "front":
        other = n.folder/"other.md"
        other.write_text("other\n")
        reads, timers, said = n.play(f"open {n.note}", "stay 500", f"open {other}", "stay 1000", "say-reads", lambda: n.write("one\n"), "stay 4500", "say-reads", f"open {n.note}", "stay 700", "say-reads", "menu 7", "quit?")
        # A tab behind another one can wait until it comes to the front.
        assert shown(reads)[1:] == [[], ["one\n"]], said
    elif act == "edit":
        reads, timers, said = n.play(f"open {n.note}", "menu 51", "type A", "stay 500", lambda: n.write("base\ntheirs\n"), "stay 4500", "menu 52", "notice-idle", "say-status",
                                     "source-bytes Abase␊theirs␊", f"panel {n.folder.parent/'copy.md'}", "menu 53", "reader-idle", "menu 7", "quit?")
        # The app doesn't save there yet. The page has both texts, and so has a copy on this computer.
        assert "can only be read for now" in str(said), said
        assert n.note.read_text() == "base\ntheirs\n" and (n.folder.parent/"copy.md").read_text() == "Abase\ntheirs\n", said
    elif act == "gone":
        reads, timers, said = n.play(f"open {n.note}", "stay 500", "say-reads", lambda: n.note.unlink(), "stay 4500", lambda: n.write("back\n"), "stay 4500", "say-reads", "menu 7", "quit?")
        assert shown(reads)[1] == ["back\n"], said
    else:
        replace = act == "replaced"
        reads, timers, said = n.play(f"open {n.note}", "stay 500", "say-reads", lambda: n.write("one\n", replace), "stay 4500", "say-reads", "stay 11000", "say-reads", "menu 7", "quit?")
        # Seen once, and an unchanged note is not read again. A look takes up to half a second on a slow Mac.
        assert shown(reads) == [["base\n"], ["one\n"], []] and 2 <= timers[-1] <= 4, (timers, said)


cases = [("nothing rings on an ordinary disk", idle), ("no watcher, written into", lambda n: refused(n, False)), ("no watcher, replaced", lambda n: refused(n, True)), ("the folder comes back", folder)]
if mac:
    cases += [(f"another computer's drive, {x}", lambda n, x=x: silent(n, x)) for x in ("written into", "replaced", "focus", "front", "edit", "gone")]
with tempfile.TemporaryDirectory(**({"ignore_cleanup_errors": True} if windows else {})) as tmp:
    top, layer = Path(tmp).resolve(), None
    if not windows:
        layer = top/"layer.so"
        subprocess.run(["cc", *(["-dynamiclib"] if mac else ["-shared", "-fPIC"]), "-O1", "-Wall", "-Werror", here/"no_watcher.c", "-o", layer, *([] if mac else ["-ldl"])], check=True)

    def one(i):
        root = top/str(i)/"session-proof"
        root.mkdir(parents=True)
        cases[i][1](Notes(root, layer))
    failed = 0
    # They mostly wait.
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        for i, job in enumerate([pool.submit(one, i) for i in range(len(cases))]):
            try:
                job.result()
                print("PASS", cases[i][0], flush=True)
            except Exception as e:
                failed = 1
                print("FAIL", cases[i][0], repr(e)[:1500], flush=True)
sys.exit(failed)
