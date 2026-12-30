"""Stop the app, or let the disk fail, at one chosen file step after another. Linux only.

Usage: fault_steps.py APP count|kill|fail|each|full ROUNDS SEED [SCENARIO]
"count" runs without a fault and must come first: it notes how many file steps each script has.
"each" fails every step of every script once, in turn: ROUNDS 0 runs them all, SEED picks the error.
"full" gives each round a small disk of its own that fills up and later has room again (needs sudo).
At every stop in a script the note on disk is compared with what the status line says. In the end the
note or its recovery draft must hold every word that was typed before the last stop, also after a
clean restart, and no byte may be there that nobody wrote. A failed step may call off a quit.
"""
import collections
import concurrent.futures
import errno
import os
from pathlib import Path
import random
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time

exe = Path(sys.argv[1]).resolve()
mode, rounds, first = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
only = sys.argv[5] if len(sys.argv) > 5 else ""
shim = exe.parent/"fault_steps.so"
MAX = 2**64-1
BASES = [b"base\n", b"one\r\ntwo\r\n", b"\xef\xbb\xbfmark\r\nend", b"last", "é猫 👩‍👩‍👧\n\n".encode(), b"line of words\n"*9000]
SAVE, SAVE_AS, RECREATE, KEEP, NEW, SOURCE, QUIT = "menu 52", "menu 53", "menu 119", "menu 60", "menu 3", "menu 51", "menu 7"


def journal(raw):
    """Every text one recovery log can give back, newest last. Written apart from the app's own reader."""
    if len(raw) < 40: return []
    magic, rev, p, n = struct.unpack_from("<4Q", raw)
    base = raw[32+p:32+p+n]
    at = 32+p+n
    if magic == 0x534d444c4f470003: at += 8+struct.unpack_from("<Q", raw, at)[0]
    at += 8
    if at > len(raw): return []
    bom = base.startswith(b"\xef\xbb\xbf") and magic != 0x534d444c4f470002
    doc = base[3:] if bom else base
    out = [base]
    while len(raw)-at >= 16:
        size, = struct.unpack_from("<Q", raw, at)
        if size > len(raw)-at-16: break
        body = raw[at+8:at+8+size]
        at += size+16
        i, edits = 0, []
        while i < len(body):
            a, gone, more = struct.unpack_from("<3Q", body, i)
            i += 24
            if a == MAX: bom = gone == 1; continue
            if a == MAX-1: i += gone+more; continue
            edits.append((a, gone, body[i:i+more]))
            i += more
        for a, gone, value in reversed(edits): doc = doc[:a]+value+doc[a+gone:]
        out.append((b"\xef\xbb\xbf" if bom else b"")+doc)
    return out


class Case:
    def __init__(self, seed, tmp):
        self.seed, self.rng = seed, random.Random(seed*7919+13)
        self.root = Path(tmp)/"session-proof"
        self.root.mkdir(mode=0o700)
        self.home = Path(tmp)/"home"
        self.home.mkdir()
        self.name = only or self.rng.choice(sorted(SCENARIOS))
        self.base = self.rng.choice(BASES)
        self.note = self.root/"note.md"
        self.typed, self.outside, self.confirmed = [], [], 0
        self.syncs, self.idle = 0, 0
        self.told = []
        self.void, self.shown, self.start = set(), False, 0
        (self.home/"config").write_text(f"autosave = {'true' if self.rng.random() < .7 else 'false'}\n")

    def word(self):
        self.typed.append(f"w{len(self.typed):02}q{self.seed % 97:02}-".encode())
        return "type "+self.typed[-1].decode()

    def add(self, replace):
        """What another program does to the note while the app has it open."""
        line = f"o{len(self.outside):02}z{self.seed % 97:02}\n".encode()
        try: now = self.note.read_bytes()
        except FileNotFoundError: return
        if now and not now.endswith(b"\n"): line = b"\n"+line
        if replace:
            other = self.root/"other.tmp"
            other.write_bytes(now+line)
            os.replace(other, self.note)
        else:
            with self.note.open("ab") as f: f.write(line)
        self.outside.append(line.strip())

    def play(self, script, fault=None, timeout=90):
        """Returns exit code, words of the last stop reached, and what the app said."""
        lines, actions = [], {}
        self.shown = False
        for step in script:
            if isinstance(step, tuple):
                self.syncs += 1
                actions[self.syncs] = step
                (self.root/f".writer-ready{self.syncs}").touch()
                lines += ["say-status", f"wait-for-writer {self.syncs}"]
            else: lines.append(step)
        steps = Path(self.home)/"steps"
        steps.write_text("\n".join(lines)+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.home), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.root), SIMPLEMD_BLOOD_DRAW="cpu")
        log = self.home/"fault.log"
        log.unlink(missing_ok=True)
        env.update(LD_PRELOAD=str(shim), FAULT_ROOT=str(self.root), FAULT_LOG=str(log), **{k: str(v) for k, v in (fault or {}).items()})
        said, order = [], sorted(actions)
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL) as child:
            timer = threading.Timer(timeout, child.kill)
            timer.start()
            for raw in child.stderr:
                line = raw.decode("utf-8", "replace").rstrip()
                said.append(line)
                if not line.startswith("status [") or not order: continue
                k = order.pop(0)
                words, act = actions[k]
                self.at_stop(line[8:-1], words, child, fault)
                if act: act()
                os.rename(self.root/f".writer-ready{k}", self.root/f".writer-done{k}")
            code = child.wait()
            hung = not timer.is_alive()
            timer.cancel()
        assert not hung, (self.seed, self.name, "hung", said[-6:], fault)
        self.steps = log.read_text().splitlines() if log.exists() else []
        self.said = said
        if os.environ.get("FAULT_TALK"): print(self.seed, code, "\n  ".join(said), "\n  ", self.steps[-3:], flush=True)
        return code, said

    def stop(self, act=None): return (len(self.typed), act)

    def at_stop(self, status, words, child, fault):
        self.told.append(status)
        # Editing never began, so what was typed went nowhere and nobody saw it. Once it began this no longer counts.
        self.shown = self.shown or (status != "" and not status.startswith("File missing"))
        if not self.shown: self.void |= set(self.typed[self.start:words])
        fails = mode == "full" or fault and "FAULT_KILL" not in fault
        if child.poll() is not None: return
        if status.startswith("Saved"):
            files = [f.read_bytes() for f in self.root.glob("*.md")]
            assert any(all(w in f for w in self.typed[:words] if w not in self.void) for f in files), (self.seed, self.name, "said Saved", words, [f[:200] for f in files], fault)
        if not fails and child.poll() is None:
            self.confirmed = max(self.confirmed, words)
            if child.poll() is None: self.held(words, "at a stop")

    def versions(self):
        out = []
        for f in self.root.iterdir():
            if f.is_file() and not f.name.startswith(".writer"): out.append(f.read_bytes())
        drafts = self.root/".drafts"
        if drafts.exists():
            for f in drafts.iterdir():
                try: texts = journal(f.read_bytes())
                except FileNotFoundError: continue
                out += texts[-1:]
        return out

    def held(self, words, when):
        # A log can be replaced while it is read. Look a few times before calling a word lost.
        for _ in range(6):
            texts = self.versions()
            if not set(self.typed[:words])-self.void and not self.outside and (texts or self.name in ("new", "recover_new", "gone")): break
            if any(all(w in t for w in self.typed[:words] if w not in self.void) for t in texts) and all(any(o in t for t in texts) for o in self.outside): break
            time.sleep(.03)
        else: raise AssertionError((self.seed, self.name, "words lost "+when, words, self.typed, self.outside, [t[:160] for t in texts]))

    def clean(self):
        """Nothing in a note that nobody wrote."""
        for f in self.root.glob("*.md"):
            text = f.read_bytes()
            for w in self.typed+self.outside: text = text.replace(w, b"", 1)
            assert text.replace(b"\r", b"").replace(b"\n", b"") in (self.base.replace(b"\r", b"").replace(b"\n", b""), b""), (self.seed, self.name, f.name, text[:200])


def edit(c):
    c.note.write_bytes(c.base)
    return [], [f"open {c.note}", SOURCE, c.word(), c.stop(), SAVE, c.stop(), c.word(), SAVE, c.stop(), c.word(), c.stop(), QUIT]


def outside(c):
    c.note.write_bytes(c.base)
    first, second = c.rng.random() < .5, c.rng.random() < .5
    return [], [f"open {c.note}", SOURCE, c.word(), SAVE, c.stop(lambda: c.add(first)), "say", c.word(), SAVE, c.stop(lambda: c.add(second)),
        c.word(), SAVE, c.stop(), QUIT]


def gone(c):
    c.note.write_bytes(c.base)
    return [], [f"open {c.note}", SOURCE, c.word(), c.stop(lambda: c.note.unlink(missing_ok=True)), c.word(), c.stop(), RECREATE, c.stop(),
        c.word(), SAVE, c.stop(), QUIT]


def new(c):
    return [], [NEW, c.word(), c.stop(), f"panel {c.root/'new.md'}", SAVE_AS, c.stop(), c.word(), SAVE, c.stop(),
        f"panel {c.root/'second.md'}", SAVE_AS, c.word(), SAVE, c.stop(), QUIT]


def recover(c):
    c.note.write_bytes(c.base)
    before = [f"open {c.note}", SOURCE, c.word(), SAVE, c.word(), c.stop(), "die"]
    return before, ["say", c.stop(), c.word(), c.stop(), KEEP, c.stop(), c.word(), SAVE, c.stop(), QUIT]


def recover_new(c):
    before = [NEW, c.word(), c.stop(), "die"]
    return before, ["say", c.stop(), c.word(), c.stop(), f"panel {c.root/'new.md'}", SAVE_AS, c.stop(), c.word(), SAVE, c.stop(), QUIT]


def fill(c, room):
    """Leave this many bytes on the round's own disk."""
    filler = c.root/".writer-filler"
    filler.unlink(missing_ok=True)
    left = os.statvfs(c.root)
    with filler.open("wb", 0) as f: f.write(b"x"*max(0, left.f_bavail*left.f_bsize-room))


def full(c):
    """The disk fills while the note is open, a save and the recovery log meet it, then there is room again."""
    c.base = b"line of words\n"*c.rng.choice([1, 300, 3000, 9000])
    c.note.write_bytes(c.base)
    room = lambda: c.rng.choice([0, 0, 4096, 8192, 20480, 65536, 131072, 200000])
    rooms = [room() for _ in range(4)]
    out = [f"open {c.note}", SOURCE, c.word(), c.stop(lambda: fill(c, rooms[0]))]
    for r in rooms[1:]: out += [c.word(), "reader-idle", SAVE, c.stop(), c.word(), "reader-idle", c.stop(lambda r=r: fill(c, r))]
    if c.rng.random() < .3: return [], out+[c.word(), QUIT, "quit?"]
    return [], out+[c.word(), SAVE, "reader-idle", c.stop(lambda: fill(c, 3000000)), c.word(), SAVE, "reader-idle", SAVE, "reader-idle"]+["reader-idle"]*c.idle+[c.stop(), QUIT]


SCENARIOS = {f.__name__: f for f in (edit, outside, gone, new, recover, recover_new)}


def on_full(c, idle=0):
    c.idle = idle
    _, script = full(c)
    code, said = c.play(script)
    left = sorted(f.name for f in c.root.iterdir() if f.name.startswith("simplemd-"))
    if script[-1] == "quit?":
        # Quitting without room is called off, or the words are safe.
        if code == 0: c.held(len(c.typed), "after a quit on a full disk")
        else: assert any("FAILED quit?" in s for s in said), (c.seed, "full", code, said[-5:])
        c.clean()
        return "full", len(c.steps), "quit while full" if code == 0 else "stayed open while full", c.told
    assert code == 0, (c.seed, "full", code, said[-5:])
    # After repeated failures the recovery log waits up to 30 seconds before it is tried again.
    waits = c.told[-1].startswith("Recovery failed") and not idle and all(w in c.note.read_bytes() for w in c.typed)
    assert c.told[-1].startswith("Saved") or waits, (c.seed, "full", "not saved with room again", c.told, c.typed, [(f.name, f.stat().st_size, f.read_bytes()[:90]) for f in c.root.glob("*.md")], c.steps[-60:])
    assert len(c.steps) < 6000, (c.seed, "full", "file steps without end", len(c.steps))
    c.held(len(c.typed), "after a full disk")
    c.clean()
    code, said = c.play(["say", "say"])
    assert code == 0, (c.seed, "full", code, said[-5:])
    c.held(len(c.typed), "after a clean start")
    return "full", len(c.steps), f"quit, {len(left)} copies left"+(", log still waiting" if waits else ""), c.told


def one(seed):
    with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
        c = Case(seed, tmp)
        if mode == "each": c.name, at = EACH[seed]
        if mode == "full":
            subprocess.run(["sudo", "-n", "mount", "-t", "tmpfs", "-o", f"size=4m,mode=700,uid={os.getuid()},gid={os.getgid()}", "fault-steps", c.root], check=True)
            try: return on_full(c, int(os.environ.get("FAULT_IDLE", "0")))
            finally: subprocess.run(["sudo", "-n", "umount", c.root], check=True)
        before, script = SCENARIOS[c.name](c)
        if before:
            # The driver stops at a step it does not know, without closing the note.
            c.play(before[:-1]+["no-such-step"])
            c.start = next(i for i, w in enumerate(c.typed) if "type "+w.decode() in script)
        if mode == "count":
            code, said = c.play(script)
            assert code == 0, (seed, c.name, said[-5:])
            c.held(len(c.typed), "without a fault")
            c.clean()
            return c.name, len(c.steps), "plain", c.told
        if mode != "each": at = c.rng.randrange(1, LENGTH[c.name]+1)
        if mode == "kill":
            fault = dict(FAULT_AT=at, FAULT_KILL=c.rng.choice(["before", "after", "half"]))
            code, said = c.play(script, fault)
            died = code == -signal.SIGKILL
            assert died or code == 0, (seed, c.name, code, said[-5:])
            if not died: c.confirmed = len(c.typed)
            c.held(c.confirmed, "after the kill")
            if os.environ.get("FAULT_CONTROL"):
                # A control: with the recovery copies thrown away this proof has to fail.
                for f in (c.root/".drafts").glob("draft-*"): f.unlink()
            kills = int(died)
            while c.rng.random() < .5 and kills < 4:
                # Kill the next starts too, in their first steps.
                code, said = c.play(["say", "say"], dict(FAULT_AT=c.rng.randrange(1, 60), FAULT_KILL=c.rng.choice(["before", "after", "half"])))
                c.held(c.confirmed, "after a killed start")
                if code != -signal.SIGKILL: break
                kills += 1
            code, said = c.play(["say", "say"])
            assert code == 0, (seed, c.name, code, said[-5:])
            c.held(c.confirmed, "after a clean start")
            c.clean()
            return c.name, kills, "died" if died else "lived", c.told
        errors = [errno.EIO, errno.ENOSPC, errno.EACCES, errno.EBUSY, errno.ENOENT]
        fault = dict(FAULT_AT=at, FAULT_FOR=c.rng.choice([1, 1, 2, 5, 20, 100000]), FAULT_ERR=c.rng.choice(errors))
        if mode == "each": fault.update(FAULT_FOR=1, FAULT_ERR=errors[first % len(errors)])
        # After one failed step the note can be saved again, and once it is, the second try to quit works.
        more = [SAVE, "reader-idle", "say-status", QUIT, QUIT] if mode == "each" else [QUIT]
        code, said = c.play(script[:-1]+more+["quit?"], fault)
        quit = code == 0
        if quit: c.held(len(c.typed), f"after a quit with {fault} {c.steps[at-1:at]}")
        else: assert code == 1, (seed, c.name, code, said[-5:], fault)
        c.clean()
        last = next(s for s in reversed(said) if s.startswith("status ["))
        assert mode != "each" or quit or last != "status [Saved]", (seed, c.name, "saved, and still no way to quit", fault, c.steps[at-1])
        assert len(c.steps) < 4*LENGTH[c.name], (seed, c.name, "file steps without end", len(c.steps), fault, c.steps[-9:])
        if quit:
            code, said = c.play(["say", "say"])
            assert code == 0, (seed, c.name, code, said[-5:])
            c.held(len(c.typed), "after a clean start")
        return c.name, 1, "quit" if quit else "stayed open", c.told


subprocess.run(["clang", "-O1", "-shared", "-fPIC", "-o", shim, Path(__file__).with_name("fault_steps.c"), "-ldl"], check=True)
LENGTH = {}
lengths = exe.parent/"fault_steps.length"
if mode != "count" and lengths.exists():
    LENGTH = {k: int(v) for k, v in (line.split() for line in lengths.read_text().splitlines())}
EACH = [(name, at) for name in sorted(LENGTH) if only in ("", name) for at in range(1, LENGTH[name]+1)] if mode == "each" else []
seeds = range(len(EACH)) if mode == "each" else range(first, first+rounds)
began, bad, seen, kills = time.monotonic(), [], collections.Counter(), 0
longest = collections.Counter()
with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("FAULT_JOBS", "6"))) as pool:
    for job in concurrent.futures.as_completed([pool.submit(one, s) for s in seeds]):
        try: name, n, how, told = job.result()
        except AssertionError as e:
            bad.append(e)
            print("FAULT", e, flush=True)
            continue
        seen[f"{name} {how}"] += 1
        kills += n
        longest[name] = max(longest[name], n)
        if mode == "count" and os.environ.get("FAULT_TALK"): print(name, n, told)
if mode == "count": lengths.write_text("".join(f"{k} {v}\n" for k, v in longest.items()))
print(mode, "rounds", len(seeds), "seeds from", first, dict(sorted(seen.items())), "kills" if mode == "kill" else "steps", kills, "seconds", round(time.monotonic()-began))
sys.exit(1 if bad else 0)
