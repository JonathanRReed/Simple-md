#!/usr/bin/env python3
"""Notes that are listed while their text is still in the cloud, as with iCloud Drive and OneDrive.

  cloud_notes.py APP [CLOUD_DRIVE_EXE]

Headless, on disposable notes, without an account. On Windows the files are real: the system asks a
cloud drive of our own for the text (windows/cloud_drive.c). macOS has no such way without an account,
so cloud_files.c is loaded into the app and makes every read of a file named cloud... slow or fail, as
the system does for such a file.
"""
import errno
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD") and sys.platform in ("darwin", "win32")
windows = sys.platform == "win32"
exe = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent


class Cloud:
    def __init__(self, root, layer):
        self.root, self.layer = root, layer
        self.cloud, self.guard, self.folder = root/"answers", root/"notes", root/"notes/drive"
        for p in (self.cloud, self.guard, self.folder, root/"home"):
            p.mkdir()
        (self.cloud/"text").mkdir()
        (root/"home/config").write_text("autosave = false\n")
        self.note = self.folder/"cloud-note.md"
        self.rule("go")
        self.server = None
        if windows:
            self.server = subprocess.Popen([layer, self.folder, self.cloud], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
            line = self.server.stdout.readline().strip()
            assert line == "ready", line
        self.add(self.note.name, "base\n")

    def ask(self, line):
        self.server.stdin.write(line+"\n")
        self.server.stdin.flush()
        return self.server.stdout.readline().strip()

    def close(self):
        if self.server:
            self.server.stdin.write("quit\n")
            self.server.stdin.close()
            self.server.wait(20)

    def add(self, name, text):
        """The note is in the list, and its text is in the cloud."""
        if self.server:
            (self.cloud/"text"/name).write_bytes(text.encode())
            assert (got := self.ask(f"list {name}")) == "ok", got
            assert (got := self.ask(f"where {name}")) == "cloud", got
        else:
            (self.folder/name).write_text(text)

    def rule(self, text):
        new = self.cloud/"rule.new"
        new.write_text(text)
        new.replace(self.cloud/"rule")

    def away(self, text):
        """The system took the text off the disk again."""
        if self.server:
            assert (got := self.ask(f"away {self.note.name}")) == "ok", got
            assert (got := self.ask(f"where {self.note.name}")) == "cloud", got
        self.rule(text)
        for p in self.cloud.glob("here-*"):
            p.unlink()

    def reads(self):
        log = self.cloud/"log"
        return [x.split(" ", 2) for x in log.read_text().splitlines()] if log.exists() else []

    def drafts(self):
        return list(self.guard.rglob("*.smd"))

    def left(self):
        """Files beside the note that a person would see."""
        return sorted(p.name for p in self.folder.iterdir() if p != self.note)

    def play(self, *script):
        """Steps for the app. It waits for a function. `now STEP` may not hold the window up."""
        lines, acts, said, says, quick = [], [], [], 0, []
        for x in script:
            if callable(x):
                acts.append(x)
                lines += ["say-status", f"wait-for-writer {len(acts)}"]
            elif x.startswith("now "):
                quick.append((says, x))
                says += 2
                lines += ["say", x[4:], "say"]
            else:
                says += x == "say"
                lines.append(x)
        for p in self.guard.glob(".writer*"):
            p.unlink()
        steps = self.root/"steps"
        steps.write_text("\n".join(lines)+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.guard), SIMPLEMD_BLOOD_DRAW="cpu")
        if not windows:
            env |= {"CLOUD": str(self.cloud), "DYLD_INSERT_LIBRARIES": str(self.layer)}
        done, times = 0, []
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
            for line in child.stderr:
                said.append(line.rstrip())
                if line.startswith("windows "):
                    times.append(time.monotonic())
                if line.startswith("status [") and done < len(acts):
                    acts[done]()
                    done += 1
                    (self.guard/f".writer-done{done}").touch()
            code = child.wait(30)
        self.since = time.monotonic()-times[-1] if times else 0
        # The window never waits for the cloud.
        slow = [r for r in self.reads() if r[0] == "1" and int(r[1]) >= 1000]
        slow += [(x, times[i+1]-times[i]) for i, x in quick if i+1 < len(times) and times[i+1]-times[i] > 1.8]
        assert not slow, (slow, said)
        return code, said


def folder(c):
    """Lists, Open Quickly, writing and saving beside such notes download nothing."""
    for i in range(40):
        c.add(f"cloud-{i}.md", f"text {i}\n")
    (c.folder/"package.json").write_text("{}")
    start = c.folder/"start.md"
    start.write_text("".join(f"[{i}](cloud-{i}.md)\n" for i in range(40)))
    c.rule("err 11")
    code, said = c.play(f"open {start}", "menu 35", "type cloud-3", "choices "+"|".join(f"cloud-{i}.md" for i in (3, *range(30, 40), 13, 23)), "key 27 0", "menu 51", "type A", "menu 52", "reader-idle",
                        "say-status", "menu 7", "quit?")
    assert code == 0 and start.read_text().startswith("A"), (code, said)
    assert not c.reads(), c.reads()


def opened(c):
    """A note that takes a moment opens, and takes words after that."""
    c.rule("wait 2500")
    code, said = c.play(f"open {c.note}", "say", "menu 51", "type A", "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
    assert code == 0 and c.note.read_text() == "Abase\n" and not c.drafts(), (code, said, c.note.read_text())
    assert c.reads() and not c.left(), (c.reads(), c.left())


def edit(c):
    """The text went away again between reading and Edit."""
    code, said = c.play(f"open {c.note}", lambda: c.away("wait 2500"), "now menu 51", "notice-idle", "notice-idle", "menu 51",
                        "type A", "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
    assert code == 0 and c.note.read_text() == "Abase\n" and not c.drafts(), (code, said, c.note.read_text())


def save(c, rule):
    """The text went away while words were typed. No save is claimed, no word is lost, and later it works."""
    code, said = c.play(f"open {c.note}", "menu 51", "type A", lambda: c.away(rule), "menu 52", "reader-idle",
                        lambda: c.rule("go"), "notice-idle", "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
    first = [x for x in said if x.startswith("status [")][1]
    assert rule.startswith("wait") or "Saved" not in first, said
    assert code == 0 and c.note.read_text() == "Abase\n" and not c.drafts() and not c.left(), (code, said, c.note.read_text(), c.left())


def leave(c):
    """Closing and quitting do not wait for a text that went away."""
    code, said = c.play(f"open {c.note}", "menu 51", "type A", "menu 52", "reader-idle", lambda: c.away("wait 4000"), "say", "menu 7", "quit?")
    assert c.since < 1.8, (c.since, said)
    c.rule("go")
    assert code == 0 and c.note.read_text() == "Abase\n", (code, said)


cases = [("folder", folder), ("opened", opened), ("edit", edit), ("save, slow", lambda c: save(c, "wait 2500")),
         ("save, refused", lambda c: save(c, f"err {errno.EDEADLK}")), ("save, timed out", lambda c: save(c, f"err {errno.ETIMEDOUT}")),
         ("leave", leave)]
if windows:
    cases = [x for x in cases if x[0] != "save, timed out"]
with tempfile.TemporaryDirectory(**({"ignore_cleanup_errors": True} if windows else {})) as tmp:
    if windows:
        layer = Path(sys.argv[2]).resolve()
    else:
        layer = Path(tmp).resolve()/"layer.dylib"
        subprocess.run(["clang", "-dynamiclib", "-O1", "-Wall", "-Werror", here/"cloud_files.c", "-o", layer], check=True)
    failed = 0
    for i, (name, run) in enumerate(cases):
        root = Path(tmp).resolve()/str(i)
        root.mkdir()
        cloud = None
        try:
            cloud = Cloud(root, layer)
            run(cloud)
            print("PASS", name, flush=True)
        except Exception as e:
            failed = 1
            print("FAIL", name, repr(e)[:1800], flush=True)
        finally:
            if cloud:
                cloud.close()
sys.exit(failed)
