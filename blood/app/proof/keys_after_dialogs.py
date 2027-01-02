"""GitHub's Macs only: after a dialog closes, the next letters go into the note without a click.

keys_after_dialogs.py APP.app opens the app as Finder does and uses the real keyboard."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

os.environ.setdefault("HAND", "")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"packaging/claims"))
from hands import keys, run, write


def palette(name):
    keys("cmd", "shift", "p")
    time.sleep(.6)
    write(name)
    time.sleep(.5)
    keys("Return")


def page(show):
    """Print and Export belong to the page, so the note is left and entered again."""
    keys("Escape")
    time.sleep(.5)
    show()
    time.sleep(3)
    # The first look for printers makes macOS ask about the local network, in a window of its own.
    asked = run("osascript", "-e", 'tell application "System Events" to tell process "UserNotificationCenter" to '
                'click (first button of window 1 whose name starts with "Don")', check=False)
    if "button" in asked and "rror" not in asked:
        print("    answered a question from macOS", flush=True)
        time.sleep(1)
    keys("Escape")
    time.sleep(1)
    keys("cmd", "alt", "1")


def line(close):
    palette("Go to Line")
    time.sleep(.8)
    close()


def panel(*shortcut):
    keys(*shortcut)
    time.sleep(2)
    keys("Escape")


TRIES = {
    "Go to Line": lambda: line(lambda: (write("5"), keys("Return"))),
    "Go to Line, Escape": lambda: line(lambda: keys("Escape")),
    "Open": lambda: panel("cmd", "o"),
    "Save As": lambda: panel("cmd", "shift", "s"),
    "Save As from the Find bar": lambda: (keys("cmd", "f"), time.sleep(.5), panel("cmd", "shift", "s"), time.sleep(.8), keys("Escape")),
    "Second window": lambda: (palette("New Window"), time.sleep(2), keys("cmd", "w")),
    "Settings": lambda: (keys("cmd", ","), time.sleep(1.5), keys("cmd", "w")),
    "Print": lambda: page(lambda: keys("cmd", "p")),
    "Export": lambda: page(lambda: palette("Export as PDF")),
}
app = Path(sys.argv[1]).resolve()
missing = []
for name, show in TRIES.items():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        (root/"profile").mkdir()
        (root/"profile/config").write_text("autosave = false\n")
        note = root/"Note.md"
        note.write_text("".join(f"Line {i}.\n\n" for i in range(1, 12)))
        opened = subprocess.Popen(["open", "-n", "-W", "-a", app, "--env", f"SIMPLEMD_BLOOD_HOME={root/'profile'}",
                                   "--env", f"SIMPLEMD_BLOOD_EDIT_ONLY={root}", note])
        time.sleep(3)
        keys("cmd", "alt", "1")
        time.sleep(.8)
        show()
        time.sleep(1)
        write("zqk")
        time.sleep(.5)
        keys("cmd", "s")
        time.sleep(1)
        there = "zqk" in note.read_text()
        print("ok " if there else "NO ", name, flush=True)
        if not there:
            missing.append(name)
            run("screencapture", "-x", f"build/window-results/keys-after-{name.replace(' ', '-').replace(',', '')}.png", check=False)
        run("pkill", "-9", "-x", "simplemd-blood", check=False)
        opened.wait(20)
if missing:
    sys.exit("The letters after these dialogs never reached the note: "+"; ".join(missing))
