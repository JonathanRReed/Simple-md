"""Headless proof that the text of a followed stream is not lost without the user's word.

- When the stream ends, its text gets a recovery draft at once. A kill before the first edit brings it back.
- When its tab moves to another window, the stream stops there. The text can be edited and saved,
  closing it asks, quitting keeps it, and a kill brings it back.
- When the stream breaks off with an error, the text that did arrive is kept in the same way.
- Closing a stream that is still running asks. Cancel lets it go on, Save and Don't Save end it,
  and quitting keeps the text. The command ends when the tab closes, with its pipe still open.
- A kill while the stream runs gives back what was on the page.
"""
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
sys.path.insert(0, str(Path(__file__).parent))
exe = Path(sys.argv[1]).resolve()


def read_drafts(guard):
    out = []
    for log in sorted((guard / ".drafts").glob("draft-*.smd")):
        with tempfile.TemporaryDirectory() as tmp:
            alone = Path(tmp).resolve() / "session-proof"
            (alone / ".drafts").mkdir(parents=True, mode=0o700)
            alone.chmod(0o700)
            (alone / ".drafts" / log.name).write_bytes(log.read_bytes())
            (alone / ".drafts" / log.name).chmod(0o600)
            env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(alone), SIMPLEMD_BLOOD_HOME=str(alone / "home"))
            out.append(subprocess.check_output([exe, "--journal-read"], env=env, timeout=10))
    return out


class Case:
    def __init__(self, root, name):
        self.root = root / name
        self.guard = self.root / "guard"
        self.guard.mkdir(parents=True)
        self.home = self.root / "home"
        self.home.mkdir()
        (self.home / "config").write_text("autosave = false\n", encoding="utf-8")
        self.env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.home), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.guard),
                        SIMPLEMD_BLOOD_DRAW="cpu")
        self.count = 0

    def start(self, actions, *args):
        self.count += 1
        steps = self.root / f"steps{self.count}"
        steps.write_text("\n".join(actions) + "\n", encoding="utf-8")
        return subprocess.Popen([exe, "--headless-drive", steps, *args], env=self.env,
                                stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def finish(self, p, code=0):
        rc = p.wait(timeout=20)
        err = p.stderr.read().decode("utf-8", "replace")
        assert rc == code and "FAILED" not in err, (rc, err[-1000:])

    def until(self, p, path):
        end = time.monotonic() + 10
        while not path.exists():
            assert p.poll() is None, p.stderr.read().decode("utf-8", "replace")
            assert time.monotonic() < end, f"timed out waiting for {path}"
            time.sleep(0.01)

    def comes_back(self, body):
        assert read_drafts(self.guard) == [body], read_drafts(self.guard)
        shown = body.decode().replace("\n", "␊")
        out = self.guard / "back.md"
        p = self.start(["reader-idle", f"source-bytes {shown}", f"panel {out}", "menu 52", "reader-idle", "menu 7", "quit?"])
        p.stdin.close()
        self.finish(p)
        assert out.read_bytes() == body, out.read_bytes()
        assert read_drafts(self.guard) == []


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()

    c = Case(root, "end")
    ready = c.root / "ready.png"
    p = c.start(["reader-idle", "feed 11 1", "review 0", "reader-idle", f"shot {ready}", "wait-for-writer"], "--follow", "-")
    p.stdin.write(b"Stream body")
    p.stdin.close()
    c.until(p, ready)
    p.kill()
    p.wait()
    c.comes_back(b"Stream body")
    print("A finished stream survives a kill before its first edit.", flush=True)

    # The pipe stays open in every case below, so only the move ends the stream.
    def moved(name, after, code=0):
        c = Case(root, name)
        note = c.guard / "Other.md"
        note.write_text("Other", encoding="utf-8")
        p = c.start(["reader-idle", "feed 5 0", f"open {note}", "reader-idle", "menu 103", "source-bytes Moved",
                     "review 1", "menu 104", "reader-idle", "host-count 2", "source-bytes Moved",
                     *[a.replace("GUARD", str(c.guard)) for a in after]], "--follow", "-")
        p.stdin.write(b"Moved")
        p.stdin.flush()
        return c, p

    c, p = moved("move-save", ["review 0", "edited 1", "menu 51", "writing-select 5 5", "type  on", "panel GUARD/moved.md",
                               "menu 52", "reader-idle", "edited 0", "menu 7", "quit?"])
    c.finish(p)
    assert (c.guard / "moved.md").read_bytes() == b"Moved on"
    assert read_drafts(c.guard) == []

    c, p = moved("move-close", ["close-choice cancel", "menu 101", "reader-idle",
                                "close-asked Save changes to “stdin.md”?", "source-bytes Moved",
                                "close-choice discard", "menu 101", "reader-idle",
                                "close-asked Save changes to “stdin.md”?", "host-count 1"])
    c.finish(p)
    assert read_drafts(c.guard) == []

    c, p = moved("move-quit", ["menu 7", "close-asked", "quit?"])
    c.finish(p)
    (c.guard / "Other.md").unlink()
    c.comes_back(b"Moved")

    c, p = moved("move-kill", ["shot GUARD/ready.png", "wait-for-writer"])
    c.until(p, c.guard / "ready.png")
    p.kill()
    p.wait()
    (c.guard / "Other.md").unlink()
    c.comes_back(b"Moved")
    print("A stream whose tab moves can be saved, asks on close, and survives a quit and a kill.", flush=True)

    c = Case(root, "broken")
    first = c.root / "first.png"
    p = c.start(["reader-idle", "feed 5 0", f"shot {first}", "wait-for-writer", "reader-idle", "review 0",
                 f"panel {c.guard / 'kept.md'}", "menu 52", "reader-idle", "edited 0", "menu 7", "quit?"], "--follow", "-")
    p.stdin.write(b"Whole")
    p.stdin.flush()
    c.until(p, first)
    p.stdin.write(b" part\x00")
    p.stdin.close()
    (c.guard / ".writer-done").touch()
    c.finish(p, 1)
    assert (c.guard / "kept.md").read_bytes() == b"Whole", (c.guard / "kept.md").read_bytes()
    print("A stream that breaks off keeps what was shown.", flush=True)

    # Unless a case says so, the pipe stays open to the end, so the command ends because its tab closed.
    asked = "close-asked Save changes to “stdin.md”?"

    def live(name, after, text=b"Live"):
        c = Case(root, "live-" + name)
        p = c.start(["reader-idle", f"feed {len(text) if text == b'Live' else 0} 0", *[a.replace("GUARD", str(c.guard)) for a in after]], "--follow", "-")
        p.stdin.write(text)
        p.stdin.flush()
        return c, p

    c, p = live("cancel", ["close-choice cancel", "menu 101", "reader-idle", asked, "tab-count 1", "feed 4 0", "review 1",
                           "shot GUARD/ready.png", "wait-for-writer", "reader-idle", "feed 9 1", "source-bytes Live more", "review 0"])
    c.until(p, c.guard / "ready.png")
    p.stdin.write(b" more")
    p.stdin.close()
    (c.guard / ".writer-done").touch()
    c.finish(p)
    c.comes_back(b"Live more")

    # The first chunk ends inside a character, so nothing is shown yet. The whole characters are still saved.
    c, p = live("save", ["feed-read 6", "close-choice save", "panel GUARD/kept.md", "menu 101", "reader-idle", asked, "tab-count 0"],
                b"Live" + "🌙".encode()[:2])
    c.finish(p)
    assert (c.guard / "kept.md").read_bytes() == b"Live"
    assert read_drafts(c.guard) == []

    # Save ended the stream, but no name was chosen. The text stays open as an unsaved note.
    c, p = live("unnamed", ["close-choice save", "menu 101", "reader-idle", asked, "tab-count 1", "source-bytes Live", "review 0",
                            "edited 1", "shot GUARD/ready.png", "wait-for-writer"])
    c.until(p, c.guard / "ready.png")
    p.kill()
    p.wait()
    c.comes_back(b"Live")

    c, p = live("discard", ["close-choice discard", "close-window", "reader-idle", asked, "tab-count 0"])
    c.finish(p)
    assert read_drafts(c.guard) == []

    c, p = live("quit", ["menu 7", "close-asked", "quit?"])
    c.finish(p)
    c.comes_back(b"Live")

    # A kill at any moment while the stream runs: everything that was on the page comes back.
    c, p = live("kill", ["shot GUARD/first.png", "wait-for-writer", "feed 14 0", "shot GUARD/second.png", "wait-for-writer 2"])
    c.until(p, c.guard / "first.png")
    end = time.monotonic() + 5
    while read_drafts(c.guard) != [b"Live"]:
        assert time.monotonic() < end, read_drafts(c.guard)
        time.sleep(0.02)
    (c.guard / ".writer-done").touch()
    p.stdin.write("\nmore 🌙".encode())
    p.stdin.flush()
    c.until(p, c.guard / "second.png")
    end = time.monotonic() + 2
    while read_drafts(c.guard) != ["Live\nmore 🌙".encode()]:
        assert time.monotonic() < end, read_drafts(c.guard)
        time.sleep(0.02)
    p.kill()
    p.wait()
    c.comes_back("Live\nmore 🌙".encode())

    # Kills at random moments of a fast stream. What comes back is an unbroken beginning of what was sent.
    rng, latest = random.Random(8), 0
    for i in range(8):
        c = Case(root, f"random{i}")
        p = c.start(["reader-idle"] * 40, "--follow", "-")
        sent, end = bytearray(), time.monotonic() + rng.uniform(1.2, 3)
        at = {}
        while time.monotonic() < end and len(sent) < 900_000:
            line = f"{len(sent)} wörter 🌙\r\n".encode()
            p.stdin.write(line)
            p.stdin.flush()
            sent += line
            at[len(sent)] = time.monotonic()
            time.sleep(rng.uniform(0, 0.002))
        p.kill()
        killed = time.monotonic()
        p.wait()
        body = b"".join(read_drafts(c.guard))
        assert len(body) > 1000 and sent.startswith(body), (len(body), len(sent), body[-60:])
        first_lost = min((t for n, t in at.items() if n > len(body)), default=killed)
        latest = max(latest, killed - first_lost)
        assert latest < 3, latest
    print(f"A running stream survives a kill. At most the last {latest:.2f} s were lost.", flush=True)

    c, p = live("empty", ["menu 101", "reader-idle", "close-asked", "tab-count 0"], b"")
    c.finish(p)
    assert read_drafts(c.guard) == []
    print("A running stream asks before it closes and keeps its text on quit.", flush=True)
