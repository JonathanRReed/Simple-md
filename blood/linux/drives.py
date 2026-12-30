#!/usr/bin/env python3
"""Notes on a drive that delays, fails, loses its answers or goes away, and that another program writes to.

  linux/drives.py APP [window|gone|after|lost|once|other|same|copy|apart|stepwise|away|refused|start|looks]...

Linux only, headless, with disposable notes. The drive is a FUSE file system of our own, see
drives/drive.c. `gone`, `after`, `lost`, `once`, `other`, `same`, `copy` and `apart` save one note
again and again and disturb a later step of the save each time, until a save ends before the step.
"""
import concurrent.futures
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time

here = Path(__file__).resolve().parent
exe = Path(sys.argv[1]).resolve()
drive = here.parent/"build/drive"
STEPS = 170


class Drive:
    def __init__(self, root, traits="", autosave="false"):
        self.guard = root/"session-proof"
        self.guard.mkdir(mode=0o700)
        self.home, self.at, self.back, self.ctl = (root/"home", self.guard/"drive", root/"back", root/"ctl")
        for p in (self.home, self.at, self.back, self.ctl):
            p.mkdir()
        (self.home/"config").write_text(f"autosave = {autosave}\n")
        (self.ctl/"traits").write_text(traits)
        self.note = self.at/"note.md"
        self.real = self.back/"note.md"
        self.process = subprocess.Popen([drive, self.back, self.ctl, self.at], stderr=subprocess.DEVNULL)
        end = time.monotonic()+5
        while not os.path.ismount(self.at):
            assert time.monotonic() < end, "the drive does not start"
            time.sleep(.01)

    def __enter__(self): return self

    def __exit__(self, *_):
        self.rules()
        for p in self.ctl.glob("*.reached"):
            p.with_suffix(".go").touch()
        subprocess.run(["fusermount3", "-uz", self.at], check=True)
        self.process.wait(10)

    def rules(self, *lines):
        new = self.ctl/"rules.new"
        new.write_text("".join(x+"\n" for x in lines))
        new.rename(self.ctl/"rules")

    def log(self):
        out = []
        for line in (self.ctl/"log").read_text().splitlines():
            _, thread, step, *path, _, ms = line.split(" ")
            out.append((int(thread), step, " ".join(path), int(ms)))
        return out

    def files(self): return {p.name: p.read_text() for p in self.back.rglob("*") if p.is_file()}

    def drafts(self): return list((self.guard/".drafts").glob("*.smd")) if (self.guard/".drafts").exists() else []

    def play(self, script, kill=False):
        """Steps for the app. A function runs when the app is quiet, and the app waits for it."""
        lines, acts = [], []
        for x in script:
            if callable(x):
                acts.append(x)
                lines += ["say-status", f"wait-for-writer {len(acts)}"]
            else:
                lines.append(x)
        for p in self.guard.glob(".writer*"):
            p.unlink()
        steps = self.home/"steps"
        steps.write_text("\n".join(lines)+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.home), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.guard), SIMPLEMD_BLOOD_DRAW="cpu")
        self.said, done = [], 0
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True) as app:
            self.pid = app.pid
            stop = threading.Timer(50, app.kill)
            stop.start()
            for line in app.stderr:
                if line.startswith("status ["):
                    self.said.append(line[8:].rstrip()[:-1])
                    if done < len(acts):
                        acts[done]()
                        done += 1
                        if kill and done == len(acts):
                            app.kill()
                        (self.guard/f".writer-done{done}").touch()
                elif line.startswith(("FAILED", "windows ")):
                    self.said.append(line.rstrip())
            code = app.wait()
            stop.cancel()
        return code


def scratch(): return tempfile.TemporaryDirectory(prefix="drives-")


def window(case):
    """The drive answers nothing for three seconds. The window's own thread never waits a second for it."""
    name, before, act = case
    with scratch() as tmp, Drive(Path(tmp)) as d:
        d.note.write_text("base\n")
        (d.at/"second.md").write_text("two\n")
        (d.guard/"local.md").write_text("local\n")
        start = []

        def dead():
            start.append(len(d.log()))
            d.rules("* * 1 99999 hold gone")
            threading.Timer(3, (d.ctl/"gone.go").touch).start()

        def other():
            (d.back/"o.tmp").write_text("theirs\n")
            os.replace(d.back/"o.tmp", d.real)
        script = [{"DEAD": dead, "OTHER": other}.get(x) or x.replace("@", str(d.at)).replace("%", str(d.guard)) for x in before+["DEAD"]+act]
        code = d.play(script)
        waits = [x for x in d.log()[start[0]:] if x[0] == d.pid and x[3] >= 1000]
        assert code == 0 and not waits, (name, code, waits, d.said)
    return name


edit = ["open @/note.md", "menu 51"]
windows = [("Edit", edit[:1], ["menu 51"]), ("open another note", edit, ["open @/second.md"]),
           ("quit", edit+["type A", "menu 52"], ["menu 7", "quit?"]),
           ("close the tab", edit+["type A", "menu 52", "open %/local.md"], ["menu 101", "notice-idle", "menu 101"]),
           ("save", edit+["type A"], ["menu 52", "type B", "menu 52"]),
           ("keep my version", edit+["type A", "OTHER", "reader-idle"], ["menu 60"]),
           ("revert", edit+["type A", "menu 52"], ["menu 120"]),
           ("another tab", edit+["open %/local.md"], ["menu 102", "menu 103"])]


def disturbed(mode, k, traits=""):
    """Save A, disturb step k of that save, type B, let the drive work again and save."""
    with scratch() as tmp, Drive(Path(tmp), traits) as d:
        d.note.write_text("base\n")
        seen, writer = {}, []

        def arm():
            seen["from"] = len(d.log())
            d.rules(*{"gone": [f"* * {k} 99999 err 5"], "after": [f"* * {k} 1 after 5", f"* * {k+1} 99999 err 5"],
                      "lost": [f"* * {k} 1 after 5"], "once": [f"* * {k} 1 err 5"]}.get(mode, [f"* * {k} 1 hold h"]))
            if mode in ("other", "same", "copy", "apart"):
                writer.append(threading.Thread(target=meddle))
                writer[0].start()

        def meddle():
            end = time.monotonic()+2
            while not (d.ctl/"h.reached").exists():
                if time.monotonic() > end:
                    return
                time.sleep(.001)
            seen["hit"] = True
            now = d.real if d.real.exists() else None
            seen["was"] = now.read_text() if now else ""
            if mode == "apart":
                d.real.write_text("base\ntheirs\n")
            else:
                new = d.back/"o.tmp"
                # Another text of the same length and time, or a sync program that puts ours aside.
                new.write_text("BASE\n" if mode == "same" else "base\ntheirs\n")
                if mode == "same" and now:
                    os.utime(new, ns=(now.stat().st_atime_ns, now.stat().st_mtime_ns))
                if mode == "copy" and now:
                    (d.back/"note (conflicted copy).md").write_text(now.read_text())
                os.replace(new, d.real)
            (d.ctl/"h.go").touch()

        def middle():
            for t in writer:
                t.join()
            seen["steps"] = len(d.log())-seen["from"]
            seen["files"] = d.files()
        d.play([f"open {d.note}", "menu 51", "type A", arm, "menu 52", middle, "type B", "reader-idle", "say", d.rules,
                "menu 52", "reader-idle", "menu 52", "reader-idle", "say-status", "menu 7", "quit?"])
        if "steps" not in seen:
            raise AssertionError((mode, k, d.said))
        if seen["steps"] < k:
            return None
        files, said = d.files(), d.said[1]
        about = (mode, traits, k, d.log()[seen["from"]+k-1][1:3], seen["files"], files, d.said)
        texts = "|".join(files.values())
        assert ("AB" in texts) or d.drafts(), about
        if said.startswith("Saved") and seen.get("was") == "Abase\n":
            # It was in the note, and then the other program wrote its older text over it.
            assert "AB" in texts or (d.drafts() and any("Another program removed words" in x for x in d.said)), about
        else:
            assert not said.startswith("Saved") or "A" in seen["files"].get("note.md", "").replace("BASE", ""), about
        assert "read-only" not in said, about
        if seen.get("hit"):
            assert ("BASE" if mode == "same" else "theirs") in texts, about
        elif mode in ("gone", "after", "lost", "once"):
            # Before the new text is in place nothing of ours stays beside the note.
            swapped = any("base\n" == t for n, t in seen["files"].items() if n != "note.md")
            assert swapped or files["note.md"] == "ABbase\n", about
            assert swapped or len(files) == 1 or mode in ("lost", "once"), about
        return d.log()[seen["from"]+k-1][1]


def sweep(mode, traits=""):
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        steps = [x for x in pool.map(lambda k: disturbed(mode, k, traits), range(1, STEPS+1)) if x]
    assert len(steps) > 80 and ("place" if traits else "swap") in steps, (mode, steps)
    print("PASS", mode, traits, len(steps), "steps", flush=True)


def away():
    """Another computer changed the note and no event told so. The save takes both texts, without a question."""
    with scratch() as tmp, Drive(Path(tmp), "ownino") as d:
        d.note.write_text("base\n")

        def other():
            (d.back/"o.tmp").write_text(d.real.read_text()+"theirs\n")
            os.replace(d.back/"o.tmp", d.real)
        code = d.play([f"open {d.note}", "menu 51", "type A", "menu 52", other, "type B", "menu 52", "notice-idle",
                       "menu 52", "reader-idle", "say-status", "menu 7", "quit?"])
        assert code == 0 and d.files() == {"note.md": "ABbase\ntheirs\n"} and not d.drafts(), (code, d.said, d.files())
    print("PASS away", flush=True)


def looks():
    """A note on the screen is looked at, never read, and a drive that does not answer gets one question at a time."""
    with scratch() as tmp, Drive(Path(tmp), "ownino") as d:
        d.note.write_text("base\n")
        from_ = []

        def quiet():
            from_.append(len(d.log()))

        def other():
            (d.back/"o.tmp").write_text("theirs\n")
            os.replace(d.back/"o.tmp", d.real)

        def dead():
            from_.append(len(d.log()))
            d.rules("* * 1 99999 hold gone")

        def alive():
            d.rules()
            (d.ctl/"gone.go").touch()
        code = d.play([f"open {d.note}", "stay 1000", quiet, "stay 9000", other, "stay 4500", "say-reads", dead, "stay 13000", other, alive, "say-status", "menu 7", "quit?"])
        log = d.log()
        calm = log[from_[0]:from_[1]]
        first = next(i for i, x in enumerate(calm) if x[1] == "open")
        # Before the change only questions about the note, none for its text. The one that finds the change has its own thread too.
        threads = {x[0] for x in calm[:first]}
        assert 2 <= len(threads-{d.pid}) <= 5 and {x[1] for x in calm[:first]} <= {"getattr", "fgetattr", "statfs"}, (threads, calm[:first+2])
        held = [x for x in log[from_[1]:] if x[3] >= 1000]
        assert len(held) == 1 and held[0][0] != d.pid, held
        assert code == 0, (code, d.said)
    print("PASS looks", flush=True)


def refused():
    """Another computer replaced the note, and until its folder is listed the drive refuses the old name, as SMB does."""
    with scratch() as tmp, Drive(Path(tmp), "ownino") as d:
        d.note.write_text("base\n")
        code = d.play([f"open {d.note}", "menu 51", "type A", lambda: d.rules("open note.md 1 99999 unlisted 22"), "menu 52", "reader-idle",
                       "say-status", "menu 7", "quit?"])
        assert code == 0 and d.files() == {"note.md": "Abase\n"} and not d.drafts(), (code, d.said, d.files())
    print("PASS refused", flush=True)


def start():
    """The app is stopped while the drive is gone. It starts again without the drive, then with it."""
    with scratch() as tmp, Drive(Path(tmp)) as d:
        d.note.write_text("base\n")
        d.play([f"open {d.note}", "menu 51", "type A", lambda: d.rules("* * 1 99999 err 5"), "menu 52", "type B", "notice-idle", lambda: None], kill=True)
        assert d.files() == {"note.md": "base\n"} and d.drafts(), (d.said, d.files())
        for rule in ("* * 1 99999 err 5", "* * 1 99999 hold gone", None):
            d.rules(*([rule] if rule else []))
            if rule and "hold" in rule:
                threading.Timer(3, (d.ctl/"gone.go").touch).start()
            at = len(d.log())
            d.play(["notice-idle", "say-status", "say"])
            slow = [x for x in d.log()[at:] if x[0] == d.pid and x[3] >= 1000]
            assert not slow, (rule, slow)
            words = b"".join(p.read_bytes() for p in d.drafts())
            assert words or d.files()["note.md"] == "ABbase\n", (rule, d.said, d.files())
        assert "file note.md" in " ".join(d.said), d.said
    print("PASS start", flush=True)


if __name__ == "__main__":
    assert sys.platform == "linux" and shutil.which("fusermount3")
    flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", "fuse3"], text=True).split()
    source = here/"drives/drive.c"
    if not drive.exists() or drive.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["gcc", "-O1", "-Wall", source, *flags, "-lpthread", "-o", drive], check=True)
    for name in sys.argv[2:] or ["window", "gone", "after", "lost", "once", "other", "same", "copy", "apart", "stepwise", "away", "refused", "start", "looks"]:
        if name == "window":
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                for done in pool.map(window, windows):
                    print("PASS window:", done, flush=True)
        elif name == "stepwise":
            # A drive that cannot swap two files, as with Samba.
            for mode in ("lost", "other"):
                sweep(mode, "noswap")
        elif name in ("away", "refused", "start", "looks"):
            globals()[name]()
        else:
            sweep(name)
