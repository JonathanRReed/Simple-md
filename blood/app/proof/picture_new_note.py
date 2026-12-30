"""Headless proof: a picture for a note without a file asks for the file first, then goes where the cursor was."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
png = (Path(__file__).resolve().parents[2] / "spikes/page/moon.png").read_bytes()
CANCELLED = "notice-is Image not inserted. The file was not saved."

with tempfile.TemporaryDirectory() as tmp:
    top = Path(tmp).resolve()

    def run(name, actions, data=None):
        """Plays the steps in an own folder. Returns the folder."""
        root = top / name
        root.mkdir()
        home = root / "home"
        home.mkdir()
        (home / "config").write_bytes(b"autosave = false\n")
        (root / "moon.png").write_bytes(png)
        (root / "two.png").write_bytes(png)
        (root / "bad.sh").write_bytes(png)
        if name == "readonly":
            (root / "closed").mkdir(mode=0o500)
        steps = root / "steps"
        steps.write_bytes(("\n".join(actions) + "\n").replace("@", str(root) + os.sep).encode())
        ran = subprocess.run([exe, "--headless-drive", steps, *(["-"] if data is not None else [])], env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu"),
            input=data, capture_output=True, timeout=30)
        log = ran.stderr.decode("utf-8", "replace")
        assert ran.returncode == 0 and "FAILED" not in log, (name, log[-800:])
        return root

    def text_of(root, name="New.md"):
        """The saved note with every new picture's name replaced, after checking that each file is there."""
        raw = (root / name).read_bytes().decode()
        links = re.findall(r"!\[\]\(([^)]*)\)", raw)
        for link in links:
            assert (root / unquote(link)).read_bytes() == png, link
        return re.sub(r"!\[\]\([^)]*\)", "<P>", raw), links

    new = ["menu 3", "private-paste One two three", "menu 162"]
    paste = "image-board @moon.png"
    save = "menu 52"
    cases = []

    def case(name, actions, saved=None, links=None, data=None, exact=None):
        """`saved` is the note at the end, `exact` its bytes. Without them no file and no picture may exist."""
        def check():
            root = run(name, actions, data)
            if exact is not None:
                assert (root / "New.md").read_bytes() == exact, name
            elif saved is not None:
                got = text_of(root)
                assert got[0] == saved and (links is None or got[1] == links), (name, got)
            else:
                assert not (root / "New.md").exists() and not list(root.rglob("New-*")), name
        cases.append((name, check))

    # Cancelled: the words, the selection and the disk stay as they were, and the app says so.
    for name, start in (("cancel-paste", [paste, "menu 12"]), ("cancel-drop", ["image-drop @moon.png"]), ("cancel-menu", ["image-panel @moon.png", "menu 73"])):
        case(name, [*new, "writing-select 4 7", *start, CANCELLED, "source-bytes One two three", "carets 4,7", "stdin-location",
                    "type X", "source-bytes One X three"])

    # Saved: the picture stands at the cursor. The file first got the words alone, and the next save has both.
    for name, start in (("paste", [paste, "panel @New.md", "menu 12"]), ("drop", ["panel @New.md", "image-drop @moon.png"]),
                        ("menu", ["image-panel @moon.png", "panel @New.md", "menu 73"])):
        case(name, [*new, "writing-select 4 4", *start, "pane-path @New.md", "carets 6,6", "edited 1", save, "edited 0"], "One <P>two three")
    case("before", [*new, "writing-select 4 4", paste, "panel @New.md", "menu 12"], exact=b"One two three")

    # Chosen words give way, as in a saved note, and Undo brings them back.
    case("replace", [*new, "writing-select 4 7", paste, "panel @New.md", "menu 12", save, "menu 54", "source-bytes One two three", "menu 55", save],
         "One <P> three")

    # Words typed while the file is being saved stay, and so does the cursor behind them.
    case("typed", [*new, "writing-select 4 4", paste, "panel @New.md", "paste-type new", "type -more", save], "One <P>new-moretwo three")
    case("typed-over", [*new, "writing-select 4 7", paste, "panel @New.md", "paste-type 2", "type 3", save], "One <P>23 three")

    # Several pictures go in together, one line each. One that can't be used is named, the others stay.
    case("many", [*new, "writing-select 0 0", "panel @New.md", "image-drop @moon.png|@two.png", save], "<P>\n<P>One two three", ["moon.png", "two.png"])
    case("partly", [*new, "writing-select 0 0", "panel @New.md", "image-drop @moon.png|@bad.sh", "notice-is Couldn't add all images.", save], "<P>One two three")

    # The folder takes no file: the words stay unsaved in the window, without a picture.
    if os.name != "nt" and os.geteuid() != 0:
        case("readonly", [*new, paste, "panel @closed/New.md", "menu 12", CANCELLED, "source-bytes One two three", "edited 1"])

    # A name that can't be used is explained, together with the picture.
    case("outside", [*new, paste, "panel /outside.md", "menu 12", "notice-is Choose a file in the editing folder. The image was not inserted.",
                     "source-bytes One two three", "edited 1"])

    # Text from a pipe is a note without a file too.
    case("pipe", ["in-read", "menu 51", "writing-select 3 3", paste, "panel @New.md", "menu 12", save], "One<P> two", data=b"One two")

    # Closing right after the drop waits for the answer. Cancel keeps the note open with its words.
    case("close", [*new, "writing-select 0 0", "panel @New.md", "close-choice save", "drop-and-close @moon.png"], "<P>One two three")
    case("close-cancel", [*new, "drop-and-close @moon.png", "source-bytes One two three", "edited 1"])

    # Lock for Review waits for a picture that is on its way in.
    case("lock", [*new, "panel @New.md", "menu 52", "writing-select 0 0", "drop-and-lock @moon.png", "notice-is Finish inserting the image first.",
                  "review 0", save, "menu 50", "menu 44", "review 1"], "<P>One two three")

    with ThreadPoolExecutor(3) as pool:
        for name, done in [(name, pool.submit(check)) for name, check in cases]:
            done.result()
print(f"Pictures in a new note: {len(cases)} cases passed")
