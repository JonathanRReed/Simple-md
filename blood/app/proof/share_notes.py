#!/usr/bin/env python3
"""Notes on a mounted file share, headless, on disposable notes.

  share_notes.py APP MOUNTED_FOLDER SAME_FOLDER_ON_THE_SERVER [PROGRAM_NAME_OF_THE_SERVER]

The folder that holds the mount must be a local one of our own: drafts and marks go there. With the server's program name the server also stops answering for a while (SIGSTOP), so it must be one
of our own that nobody else uses. The caller mounts and unmounts. See `file share` in blood.yml.
"""
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

assert os.environ.get("MAC_SLOT_HELD") and sys.platform in ("darwin", "linux")
exe, mounted, server = (Path(x).resolve() for x in sys.argv[1:4])
guard = mounted.parent
program = sys.argv[4] if len(sys.argv) > 4 else None
# share_calls.c, built. Then a case that fails shows what the app asked the share. APP needs a plain signature for it.
layer, calls = os.environ.get("SHARE_LAYER"), guard/"calls"


class Share:
    def __init__(self, name, home):
        self.at, self.back, self.home = mounted/name, server/name, home
        self.at.mkdir()
        self.note, self.real = self.at/"note.md", self.back/"note.md"
        self.note.write_text("base\n")
        (home/"config").write_text("autosave = false\n")

    def left(self):
        return sorted(str(p.relative_to(self.back)) for p in self.back.rglob("*"))

    def drafts(self):
        return list((guard/".drafts").glob("*.smd"))

    def play(self, *script):
        """Steps for the app. It waits for a function. `now STEP` may not hold the window up.
        A save has its own thread, and the next step waits for that one by itself."""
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
        for p in guard.glob(".writer*"):
            p.unlink()
        steps = self.home/"steps"
        steps.write_text("\n".join(lines)+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.home), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu")
        if layer:
            calls.unlink(missing_ok=True)
            env |= {"DYLD_INSERT_LIBRARIES": layer, "SHARE_CALLS": str(calls)}
        done, times = 0, []
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, text=True) as child:
            for line in child.stderr:
                said.append(line.rstrip())
                if line.startswith("windows "):
                    times.append(time.monotonic())
                if line.startswith("status [") and done < len(acts):
                    acts[done]()
                    done += 1
                    (guard/f".writer-done{done}").touch()
            code = child.wait(60)
        slow = [(x, round(times[i+1]-times[i], 2)) for i, x in quick if i+1 < len(times) and times[i+1]-times[i] > 1.8]
        assert not slow, (slow, said)
        return code, said


def saves(s):
    """Five saves in a row, each on the server. Nothing stays beside the note."""
    text = "base\n"
    script = [f"open {s.note}", "menu 51"]
    seen = []
    for word in "ABCDE":
        script += [f"type {word}", "menu 52", "reader-idle", lambda: seen.append(s.real.read_text())]
    code, said = s.play(*script, "menu 7", "quit?")
    assert seen == ["Abase\n", "ABbase\n", "ABCbase\n", "ABCDbase\n", "ABCDEbase\n"], (seen, said)
    assert code == 0 and s.left() == ["note.md"], (code, said, s.left())


def same_length(s):
    """Their change keeps the length of the note, so only a fresh look at the words shows it."""
    code, said = s.play(f"open {s.note}", "menu 51", "type A", "menu 52", "reader-idle", lambda: s.real.write_text("ABASE\n"), "type B", "menu 52", "notice-idle",
                        "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
    text = s.real.read_text()
    assert "BASE" in text and (text == "ABBASE\n" or (s.drafts() and code)), (code, text, said, s.left())


def other(s, replace, saved=True, seen=False):
    """A program on the server writes into the note while it is open here. Both keep their words. The server gives this computer no sign of it, and a Linux client can go on
    answering from its memory for as long as the note is open. `saved`: this computer saved the note before that. `seen`: another program here read the note again."""
    def writes():
        text = s.real.read_text()+"theirs\n"
        if replace:
            (s.back/"o.tmp").write_text(text)
            os.replace(s.back/"o.tmp", s.real)
        else:
            s.real.write_text(text)
    first = ["type A", "menu 52", "reader-idle"] if saved else []
    code, said = s.play(f"open {s.note}", "menu 51", *first, *([lambda: s.note.read_text()] if seen else []), writes, *(["notice-idle"] if saved else []), "type B", "menu 52", "notice-idle",
                        "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
    text = s.real.read_text()
    assert "theirs" in text and ("A" in text or not saved), (text, said)
    # One text, or a question with our words in the draft.
    assert text == ("ABbase\ntheirs\n" if saved else "Bbase\ntheirs\n") or (s.drafts() and code), (code, text, said, s.left())


def reading(s, replace):
    """A note that is only being read. The page has their words within four seconds, and an unchanged note is not read again."""
    def writes():
        text = s.real.read_text()+"theirs\n"
        if replace:
            (s.back/"o.tmp").write_text(text)
            os.replace(s.back/"o.tmp", s.real)
        else:
            s.real.write_text(text)
    code, said = s.play(f"open {s.note}", "reader-idle", "say-reads", writes, "stay 4500", "say-reads", writes, "behind", "in-front", "stay 1000", "say-reads", "stay 9000", "say-reads", "menu 7", "quit?")
    shown, now = [], []
    for x in said:
        if x.startswith("read "):
            now.append(x.split("[", 1)[1][:-1].replace("␊", "\n"))
        elif x == "reads done":
            shown.append(now)
            now = []
    assert code == 0 and shown[1:] == [["base\ntheirs\n"], ["base\ntheirs\ntheirs\n"], []], (code, shown, said)


def renamed(s):
    """Another program on this computer renames a note that is being read. The app goes along."""
    new = s.at/"new.md"
    code, said = s.play(f"open {s.note}", "reader-idle", lambda: s.note.rename(new), "stay 4500", "reader-idle", "menu 117", "say", "menu 7", "quit?")
    assert code == 0 and f"copied [{new}]" in "".join(said) and s.left() == ["new.md"], (code, said, s.left())


def move(s):
    """A move takes the note along. A file that somebody has just put there stays, though this computer still thinks the name is free."""
    there, real = s.at/"moved.md", s.back/"moved.md"
    code, said = s.play(f"open {s.note}", "menu 51", f"panel {there}", "menu 75", "reader-idle", "type A", "menu 52", "reader-idle", "menu 7", "quit?")
    assert code == 0 and s.left() == ["moved.md"] and real.read_text() == "Abase\n", (code, said, s.left())
    real.unlink()
    s.real.write_text("base\n")
    # This computer remembers for a moment that the name was in use, and the app rightly refuses that long.
    end = time.monotonic()+40
    while there.exists() and time.monotonic() < end:
        time.sleep(.1)
    code, said = s.play(f"open {s.note}", "reader-idle", f"panel {there}", "menu 75", "reader-idle", "say-status", "menu 7", "quit?")
    assert code == 0 and s.left() == ["moved.md"] and real.read_text() == "base\n", (code, said, s.left())
    real.unlink()
    s.real.write_text("base\n")
    there, real = s.at/"taken.md", s.back/"taken.md"

    def taken():
        assert not there.exists()
        real.write_text("theirs\n")
    code, said = s.play(f"open {s.note}", "menu 51", f"panel {there}", taken, "menu 75", "reader-idle", "say", "menu 7", "quit?")
    assert s.left() == ["note.md", "taken.md"] and real.read_text() == "theirs\n" and s.real.read_text() == "base\n", (code, said, s.left())


def capitals(s):
    """Only the capitals of the name change. Most file servers see one name there."""
    # Linux keeps a file that a program here just wrote open for a second, and then a hidden rest would stay. The app itself may not leave one.
    if sys.platform == "linux":
        s.real.unlink()
        s.real.write_text("base\n")
    code, said = s.play(f"open {s.note}", "menu 51", f"panel {s.at/'Note.md'}", "menu 75", "reader-idle", "type A", "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
    assert s.left() == ["Note.md"] and (s.back/"Note.md").read_text() == "Abase\n", (code, said, s.left())


def during(s):
    """Somebody on the server writes or replaces the note at any moment of our save. Their words are in the note or in a file beside it, and ours are there too, or the app asks and has them in a draft."""
    # Every repeat of this case has moments of its own.
    rng = random.Random(os.environ.get("SHARE_SEED", "1")+s.at.name.split("-")[0])
    for i in range(int(os.environ.get("SHARE_ROUNDS", "12"))):
        s.real.write_text("base\n")
        wait, replace = rng.random()*.12, i % 2

        def theirs():
            time.sleep(wait)
            if replace:
                (s.back/"o.tmp").write_text("base\ntheirs\n")
                # Whoever replaces a note that already has our words takes them out, on any disk.
                taken.append(s.real.exists() and "Mine-" in s.real.read_text())
                os.replace(s.back/"o.tmp", s.real)
            else:
                with s.real.open("a") as f:
                    f.write("theirs\n")

        def start():
            threads.append(threading.Thread(target=theirs))
            threads[0].start()
        threads, taken = [], []
        code, said = s.play(f"open {s.note}", "menu 51", "type Mine-", start, "menu 52", "notice-idle", "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
        threads[0].join()
        files = {p.name: p.read_text() for p in s.back.rglob("*") if p.is_file()}
        assert any("theirs" in x for x in files.values()), (i, wait, code, files, said)
        assert any(taken) or any("Mine-" in x for x in files.values()) or (code and s.drafts() and "Draft: Mine-" in "".join(said)), (i, wait, code, files, said)
        for p in s.back.iterdir():
            p.unlink()
        shutil.rmtree(guard/".drafts", ignore_errors=True)


def silent(s):
    """The server stops answering for six seconds. The window goes on, and the words are saved after that."""
    def pids():
        return [int(x) for x in subprocess.run(["pgrep", "-f", program], capture_output=True, text=True).stdout.split() if int(x) != os.getpid()]

    def all_of_them(sig):
        subprocess.run(["sudo", "kill", f"-{int(sig)}", *map(str, pids())], check=True)

    def stop():
        all_of_them(signal.SIGSTOP)
        threading.Timer(6, all_of_them, (signal.SIGCONT,)).start()
    local = guard/"local.md"
    local.write_text("local\n")
    code, said = s.play(f"open {s.note}", stop, "now menu 51", "notice-idle", f"now open {local}", *["notice-idle"]*3, f"open {s.note}", "menu 51", "say",
                        "type A", stop, "menu 52", f"now open {local}", *["notice-idle"]*4, f"open {s.note}", "menu 52", "reader-idle", "say-status", "menu 7", "quit?")
    assert code == 0 and s.real.read_text() == "Abase\n" and s.left() == ["note.md"], (code, said, s.left())


cases = [("saves", saves), ("written into with the same length", same_length), ("written into by another", lambda s: other(s, False)), ("replaced by another", lambda s: other(s, True)),
         ("written into before our first save", lambda s: other(s, False, False)), ("replaced before our first save", lambda s: other(s, True, False)),
         ("written into while both have it open", lambda s: other(s, False, False, True)), ("read, written into", lambda s: reading(s, False)), ("read, replaced", lambda s: reading(s, True)), ("read, renamed", renamed), ("moved", move), ("other capitals", capitals), ("changed at any moment of a save", during)]
if program:
    cases.append(("a silent server", silent))
cases = [c for c in cases if os.environ.get("SHARE_CASE", "") in c[0]]*int(os.environ.get("SHARE_TIMES", "1"))
failed = 0
for i, (name, run) in enumerate(cases):
    with tempfile.TemporaryDirectory() as home:
        folder = f"case{i}-{os.getpid()}"
        try:
            run(Share(folder, Path(home).resolve()))
            print("PASS", name, flush=True)
        except Exception as e:
            failed = 1
            print("FAIL", name, repr(e)[:1500], flush=True)
            for draft in (guard/".drafts").glob("*.smd"):
                print("draft", draft.read_bytes()[-300:], flush=True)
            if calls.exists():
                print(*calls.read_text(errors="replace").splitlines()[-260:], sep="\n", flush=True)
        shutil.rmtree(server/folder, ignore_errors=True)
        shutil.rmtree(guard/".drafts", ignore_errors=True)
sys.exit(failed)
