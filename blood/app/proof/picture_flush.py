"""Headless proof that a pasted picture is on the disk before the note can link to it.

- The whole picture is in its file and linked. On Linux, strace shows that it was flushed first.
- A picture that can't be written in full leaves no broken file and no link (not on Windows, which has no file size limit).
"""
import os
from pathlib import Path
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import zlib

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def part(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))


# Noise, so the file stays large.
picture = (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">2I5B", 600, 500, 8, 0, 0, 0, 0))
           + part(b"IDAT", zlib.compress(b"".join(b"\0" + os.urandom(600) for _ in range(500)))) + part(b"IEND", b""))


def case(root, limit=None, trace=None):
    guard = root / "guard"
    guard.mkdir(parents=True)
    note = guard / "Note.md"
    note.write_text("Text", encoding="utf-8")
    board = guard / "board.png"
    board.write_bytes(picture)
    steps = root / "steps"
    steps.write_text("\n".join([f"open {note}", "reader-idle", "menu 51", "writing-select 4 4", f"image-board {board}",
                                "menu 12", "reader-idle", "menu 52", "reader-idle", "menu 7", "quit?"]) + "\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu")

    def small_files():
        import resource
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))

    run = subprocess.run([*(trace or []), exe, "--headless-drive", steps], env=env, capture_output=True, timeout=40,
                         preexec_fn=small_files if limit else None)
    err = run.stderr.decode("utf-8", "replace")
    assert run.returncode == 0 and "FAILED" not in err, (run.returncode, err[-800:])
    made = [p for p in guard.rglob("*.png") if p != board]
    return note.read_bytes(), made


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    if sys.platform != "win32":
        text, made = case(root / "small", limit=100_000)
        assert made == [] and text == b"Text", (made, [p.stat().st_size for p in made], text)
        print("A picture that can't be written leaves no broken file and no link.", flush=True)

    log = root / "calls"
    strace = sys.platform.startswith("linux") and shutil.which("strace")
    text, made = case(root / "whole", trace=["strace", "-f", "-y", "-o", str(log), "-e", "trace=write,fsync,openat,rename,renameat2"] if strace else None)
    assert len(made) == 1 and made[0].read_bytes() == picture and made[0].name.encode() in text, (made, text)
    print("A pasted picture is whole and linked.", flush=True)
    if strace:
        calls = log.read_text(errors="replace").splitlines()

        def last(pattern):
            return max((i for i, line in enumerate(calls) if re.search(pattern, line)), default=-1)

        name, folder = re.escape(str(made[0])), re.escape(str(made[0].parent))
        wrote = last(rf"write\(\d+<{name}>")
        flushed = last(rf"fsync\(\d+<{name}>\) += 0")
        listed = last(rf"fsync\(\d+<{folder}>\) += 0")
        parent = last(rf"fsync\(\d+<{re.escape(str(made[0].parent.parent))}>\) += 0")
        saved = last(r"renameat2\(.*Note\.md")
        assert -1 < wrote < flushed < listed < saved and parent > -1, (wrote, flushed, listed, saved, parent)
        print("A pasted picture and its folder are flushed before the note is saved.", flush=True)
    else:
        print("Not checked here: the order of the flushes needs strace on Linux.", flush=True)
