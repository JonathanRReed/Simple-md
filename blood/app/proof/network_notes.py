"""Headless proof: a note on a network drive opens to read, the app says that it can't save there yet,
and a refused save loses nothing that was typed.

  network_notes.py APP [MOUNTED_FOLDER]

With a mounted folder the drive is real. The folder that holds the mount must be a local one of our own.
Without one, network_disk.c makes a folder look like a drive (Mac only).
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

assert os.environ.get("MAC_SLOT_HELD") and sys.platform in ("darwin", "linux")
exe = Path(sys.argv[1]).resolve()
SAID = "Notes on a network drive can only be read for now. Use Save As to keep a copy on this computer."
NOT_MOVED = "The note was not moved: notes on a network drive can only be read for now."
BODY = "base\n"


def files(folder):
    return {str(p.relative_to(folder)): p.read_text() for p in sorted(folder.rglob("*")) if p.is_file()}


def play(name, *steps, code=0):
    """One start of the app. The drive may not change in any case, and what is on this computer comes back."""
    at, here, home = drive/name, guard/f"{name}-here", root/f"{name}-home"
    for p in (at, here, home):
        p.mkdir()
    (at/"note.md").write_text(BODY)
    (here/"mine.md").write_text("words\n")
    (home/"config").write_text("autosave = false\n")
    want = files(at)
    script = home/"steps"
    script.write_text("\n".join(steps).replace("@D", str(at)).replace("@H", str(here))+"\n")
    run = subprocess.run([exe, "--headless-drive", script], capture_output=True, text=True, timeout=60, env=dict(
        env, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu"))
    assert (run.returncode == 0) == (code == 0), (name, run.returncode, run.stderr[-1500:])
    assert files(at) == want, (name, files(at), run.stderr[-1500:])
    return files(here), run.stderr


def cases():
    # It opens, and nothing that changes a note works. The message is there from the start.
    here, said = play("read", "open @D/note.md", "reader-idle", "say-status", "source-bytes base␊", "menu 50", "reader-idle", "menu 51", "reader-idle",
                      "type Mine", "menu 52", "reader-idle", "source-bytes base␊", "menu 7", "quit?")
    assert SAID in said and here == {"mine.md": "words\n"}, (here, said)
    # Save As starts in a folder of this computer. The copy there can be written in.
    here, said = play("copy", "open @D/note.md", "reader-idle", "panel @H/copy.md", "menu 53", "reader-idle", "notice-is Saved copy.md.", "open @H/copy.md", "reader-idle",
                      "menu 51", "type Mine-", "menu 52", "reader-idle", "menu 7", "quit?")
    assert here == {"mine.md": "words\n", "copy.md": "Mine-base\n"}, (here, said)
    # It can't be renamed or duplicated there either, and that is said too.
    for tag in (75, 74):
        here, said = play(f"name{tag}", "open @D/note.md", "reader-idle", "panel @D/other.md", f"menu {tag}", "reader-idle", f"notice-is {SAID}", "source-bytes base␊", "menu 7", "quit?")
    # New words, saved to the drive: refused, still on the page, and safe in a file of this computer.
    here, said = play("new", "menu 3", "reader-idle", "menu 51", "type Mine", "panel @D/new.md", "menu 53", "notice-idle", "say-status", "source-bytes Mine",
                      "panel @H/new.md", "menu 53", "reader-idle", "menu 7", "quit?")
    assert SAID in said and here == {"mine.md": "words\n", "new.md": "Mine"}, (here, said)
    # The same with a note of this computer, over a note that is already on the drive.
    here, said = play("over", "open @H/mine.md", "menu 51", "type Mine-", "approved-panel @D/note.md", "menu 53", "notice-idle", "say-status", "source-bytes Mine-words␊",
                      "panel @H/both.md", "menu 53", "reader-idle", "menu 7", "quit?")
    assert SAID in said and here == {"mine.md": "words\n", "both.md": "Mine-words\n"}, (here, said)
    here, said = play("move", "open @H/mine.md", "reader-idle", "panel @D/moved.md", "menu 75", "notice-idle", "say-status", "menu 52", "reader-idle", "menu 7", "quit?")
    assert NOT_MOVED in said and here == {"mine.md": "words\n"}, (here, said)
    # A quit after a refused save asks, and the next start has the words.
    here, said = play("quit", "menu 3", "reader-idle", "menu 51", "type Mine-and-more", "panel @D/new.md", "menu 53", "notice-idle", "menu 7", "quit?", code=1)
    kept = subprocess.run([exe, "--journal-read"], capture_output=True, text=True, timeout=60, env=dict(
        env, SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_HOME=str(root/"quit-home")))
    assert kept.stdout == "Mine-and-more", (kept, said)
    # Exports go through the same door.
    out = subprocess.run([exe, "export", drive/"read/note.md", "--format", "html", "-o", drive/"read/out.html"], capture_output=True, text=True, timeout=60, env=env)
    assert not (drive/"read/out.html").exists() and out.returncode, (out.returncode, out.stderr)


with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ)
    if len(sys.argv) > 2:
        drive = Path(sys.argv[2]).resolve()/"network-notes"
        guard, root = drive.parent.parent, Path(tmp).resolve()
    else:
        if sys.platform != "darwin":
            sys.exit("This needs a mounted folder.")
        root = Path(tmp).resolve()
        guard = root/"session-proof"
        drive = guard/"drive"
        layer, plain = root/"layer.dylib", root/"plain.app"
        subprocess.run(["/usr/bin/clang", "-dynamiclib", "-O1", "-Wall", "-Werror", Path(__file__).with_name("network_disk.c"), "-o", layer], check=True)
        # Only a plain signature lets the layer in.
        # Other proofs keep their folders next to the binary while they run.
        shutil.copytree(exe.parents[2], plain, symlinks=True, ignore=shutil.ignore_patterns("tmp*"))
        signed = subprocess.run(["codesign", "--force", "--deep", "-s", "-", plain], capture_output=True, text=True)
        assert not signed.returncode, signed.stderr
        exe = plain/"Contents/MacOS"/exe.name
        env |= {"DYLD_INSERT_LIBRARIES": str(layer), "NETWORK_FOLDER": str(drive)}
    drive.mkdir(parents=True)
    try:
        cases()
    finally:
        for p in (drive, guard/".drafts", *guard.glob("*-here")):
            shutil.rmtree(p, ignore_errors=True)
    print("Notes on a network drive are only read, and no word is lost.")
