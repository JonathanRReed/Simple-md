"""Compare unsaved edits with a disposable local commit in all three writing views."""
from pathlib import Path
import os
import tempfile
from watch_words_git_parity import atomic_write, git, run
from drive_cases import source

base = "The old boat is waiting."
changed = base.replace("old", "new")
one = "git-state true 1 1 1 []"
none = "git-state true 0 0 0 []"
off = "git-state false 0 0 0 []"
pause = "stay 530"
failures = []
pictures = os.environ.get("READING_PICTURES")


def check(name, mode, actions, *, initial=base, original=base, outside=False, edit=None, tries=3):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        repo = root/"repo"
        repo.mkdir()
        note = repo/"Trip.md"
        peer = repo/"Peer.md"
        peer.write_text("Peer")
        if outside:
            # Stop repository discovery at the fixture when TMPDIR is inside a checkout.
            if any((p/".git").exists() for p in root.parents):
                (repo/".git").write_text("")
        else:
            git(repo, "init", "-b", "main")
            note.write_text(original)
            git(repo, "add", ".")
            git(repo, "commit", "-m", "Start")
        note.write_text(initial)
        events = [("copied [ready]", lambda: edit(repo, note))] if edit else []
        steps = [f"open {note}", "size 860 700", *[x.replace("PEER", str(peer)) for x in actions]]
        try:
            code, log = run(root, "\n".join(steps), actions=events)
        except AssertionError as error:
            failures.append((name, mode, str(error)[-300:]))
            return
        # A busy computer can let the pause after typing run out first. Only that earns another try.
        if code and log.rstrip().endswith("LATE git-race") and tries>1:
            return check(name, mode, actions, initial=initial, original=original, outside=outside, edit=edit, tries=tries-1)
        if code:
            failures.append((name, mode, log[-300:]))
        if not edit:
            assert note.read_text()==initial


signal = ["private-paste ready", "say", "wait-for-writer"]
for tag in (51,59,84):
    mode = f"menu {tag}"
    check("keep", tag, ["menu 317", pause, one, mode, one, source(changed), "menu 317", off,
                        "menu 187", off], initial=changed)
    check("edit", tag, [mode, "menu 317", pause, none, "writing-select 4 7", "type new",
                        pause, one, source(changed), "menu 54", pause, none, source(base),
                        "menu 55", pause, one, "open PEER", off, "menu 188", one,
                        "menu 187", one, "menu 317", off, "menu 51", "menu 54", source(base)])
    check("stale", tag, [mode, "menu 317", pause, none, "writing-select 4 7", "type new",
                         "git-race", source(base), pause, none, "menu 55", pause, one, "menu 42", off])
    check("outside", tag, [mode, "menu 317", pause,
                           "git-state false 0 0 0 [This file is not in a Git repository.]", source(base)], outside=True)
    check("change", tag, [mode, "menu 317", *signal, "stay 1400", one, source(changed)],
          edit=lambda repo,note: atomic_write(note,changed))
    check("moved", tag, [mode, "menu 317", pause, one, *signal, "stay 1400", off, "writing-select 4 7",
                         "type big", "menu 317", pause, "git-state false 0 0 0 [This file is untracked.]",
                         source(base.replace("old", "big"))], initial=changed,
          edit=lambda repo,note: note.rename(repo/"Moved.md"))
    check("commit", tag, [mode, "menu 317", pause, one, *signal, "stay 1250", none,
                          "menu 317", off, source(changed)], initial=changed,
          edit=lambda repo,note: git(repo, "commit", "-am", "New baseline"))
    large = "Walk along the shore. "*5000
    check("paste", tag, [mode, "menu 317", pause, "writing-select 0 0", "private-paste "+large+"␊␊",
                         "menu 12", pause, "git-state true 1 0 0 []", source(large+"\n\n"+base),
                         "menu 54", pause, none, source(base)])
if pictures:
    old = "# Field notes\n\nThe old boat is waiting by the pier.\n\nThe tide is coming in.\n\nLook for the light."
    current = old.replace("old", "new").replace("The tide is coming in.", "Walk down to the harbor before sunset.")
    for color, theme in (("light",24),("dark",25)):
        for view in (187,51,59,84):
            check("picture", view, [f"menu {theme}", "menu 317", pause, f"menu {view}",
                  "caret-phase off" if view!=187 else "in-read", f"shot {pictures}/{color}-{view}.png",
                  "at-button Show Removed Text","click 1","removal-state true true false",
                  f"shot {pictures}/popup-{color}-{view}.png","key 27 0",source(current)],
                  initial=current, original=old)
assert not failures, failures
print("Git comparison followed modes, edits, undo, paste, tab switches, disk and commit changes.")
