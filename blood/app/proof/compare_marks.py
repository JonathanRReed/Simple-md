"""Inspect a generated Git comparison through the actual page and menu commands."""
from pathlib import Path
import tempfile
from watch_words_git_parity import git, run, write_lf

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    short = "At the old pier today."
    long = "Startmarker " + "words for a long deletion "*45 + "Endmarker"
    padding = "x"*(2*1024*1024-len(short)-2)
    cases = {
        "short": (short, short.replace("old", "new")),
        "long": (long+"\n\nNorth", "North"),
        "boundary": (short+"\n\n"+padding, short.replace("old", "new")+"\n\n"+padding),
    }
    def compare(name, steps):
        folder = root/name
        repo = folder/"repo"
        repo.mkdir(parents=True)
        git(repo, "init", "-b", "main")
        note = repo/"Changes.md"
        before, after = cases.get(name, cases["short"])
        write_lf(note, before)
        git(repo, "add", ".")
        git(repo, "commit", "-m", "Baseline")
        write_lf(note, after)

        def git_state():
            return {path: (path.stat().st_size, path.stat().st_mtime_ns)
                    for path in (repo/".git").rglob("*") if path.is_file()}

        state = git_state()
        code, out = run(folder, f"open {note}\nsize 900 540\ngit-state false 0 0 0 []\nmenu 317\nreader-idle\n"
                        +steps+"\nmenu 317\ngit-state false 0 0 0 []\nmenu 7\nquit?")
        assert note.read_bytes()==after.encode(), (name, note.read_text()[:300], out[-400:])
        now = git_state()
        assert now==state, (name, [str(p) for p in {*now, *state} if now.get(p)!=state.get(p)])
        return out[-400:] if code else ""

    cases["drag"] = cases["long"]
    checks = {
        "restore": """at-button Show Removed Text
click 1
at-button Restore Removed Text
click 1
reader-idle
source-bytes At␠the␠old␠pier␠today.
menu 51
menu 54
source-bytes At␠the␠new␠pier␠today.
menu 187
in-read
stay 500
git-state true 1 1 1 []
menu 317
git-state false 0 0 0 []
menu 317
reader-idle
git-state true 1 1 1 []""",
        "hover": """at-button Show Removed Text
removal-state true true false
key 13 0
reader-idle
source-bytes At␠the␠new␠pier␠today.
key 27 0""",
        "drag": """at-button Show Removed Text
click 1
drag-removal Start
menu 10
clipboard-is Start
key 27 0
source-bytes North""",
        "short": """git-state true 1 1 1 []
menu 316
at-button Show Removed Text
click 1
removal-state true true true
menu 10
clipboard-is old
key 27 0
removal-state false false true
menu 316
source-bytes At␠the␠new␠pier␠today.""",
        "long": """at-button Show Removed Text
click 1
removal-state true true false
info-has Startmarker
info-lacks Endmarker
at-button Copy Removed Text
scroll -5000
removal-state true true false
info-has Endmarker
info-lacks Startmarker
scroll 5000
info-has Startmarker
key 27 0
source-bytes North""",
        "boundary": "git-state true 1 1 1 []\nat-button Show Removed Text\nremoval-state true true false\nkey 27 0",
    }
    errors = {name: log for name, steps in checks.items() if (log := compare(name, steps))}
    assert not errors, errors
    print("Pinned copy, scrollable previous text, two MiB comparison and clearing marks passed.")
