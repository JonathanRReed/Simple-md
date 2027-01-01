"""window_picture.py APP OUTDIR: one real window with its title bar, light and dark. GitHub only."""
from pathlib import Path
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from PIL import ImageGrab
import window_input as ui

assert os.environ.get("GITHUB_ACTIONS") == "true"
exe, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
# The note of the launch film, and its picture size.
NOTE = """# Today

Stay in **one piece**.

## Before dinner

- [x] Water the plant
- [x] Apologize to the plant
- [ ] Do not touch the red button

## Leftovers

Half a pizza.
Nobody knows where the other half went.
"""
WIDE, HIGH = 1920, 1200


def found(pid):
    end = time.monotonic()+15
    while time.monotonic() < end:
        if window := ui.find(pid):
            return window
        time.sleep(.1)
    raise SystemExit("No window")


def frame(window):
    """The visible border, without the shadow that belongs to the window's rectangle."""
    rect = ui.RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(ui.HWND(window), 9, ctypes.byref(rect), ctypes.sizeof(rect))
    return rect.left, rect.top, rect.right, rect.bottom


for look in ("light", "dark"):
    root = Path(tempfile.mkdtemp())
    home = root/"home"
    home.mkdir()
    (home/"config").write_text(f"appearance={look}\nui-motion=off\n")
    note = root/"Today.md"
    note.write_bytes(NOTE.encode())
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_SCALE="1.5")
    proc = subprocess.Popen([exe, note], env=env)
    try:
        window = found(proc.pid)
        ui.focus(window)
        ui.gui.SetWindowPos(window, ui.con.HWND_TOPMOST, 0, 0, 0, 0, ui.con.SWP_NOSIZE)
        # The border and title bar come on top of the page.
        for _ in range(2):
            left, top, right, bottom = frame(window)
            wide, high = ui.size(window)
            ui.resize(window, wide+WIDE-(right-left), high+HIGH-(bottom-top))
            time.sleep(1)
        left, top, _, _ = frame(window)
        x, y, _, _ = ui.gui.GetWindowRect(window)
        ui.gui.SetWindowPos(window, ui.con.HWND_TOPMOST, x-left, y-top, 0, 0, ui.con.SWP_NOSIZE)
        time.sleep(3)
        print(look, ui.title(window), ui.size(window), frame(window), flush=True)
        ImageGrab.grab(frame(window)).save(out/f"{look}.png")
    finally:
        proc.kill()
