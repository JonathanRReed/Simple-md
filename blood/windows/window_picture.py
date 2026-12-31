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
NOTE = """# Night ride

Meet at the **west gate** at dusk.

## Before we leave

- [x] Patch the rear tire
- [x] Charge the lights
- [ ] Pack the blue pump

## Route

Take the canal path to the mill.
Ride back through the park.
"""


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
    (home/"config").write_text(f"appearance={look}\nmode=read\nui-motion=off\n")
    note = root/"Night ride.md"
    note.write_bytes(NOTE.encode())
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_SCALE="1.5")
    proc = subprocess.Popen([exe, note], env=env)
    try:
        window = found(proc.pid)
        ui.focus(window)
        ui.gui.SetWindowPos(window, 0, 40, 40, 0, 0, ui.con.SWP_NOSIZE | ui.con.SWP_NOZORDER)
        ui.resize(window, 1800, 798)
        time.sleep(3)
        print(look, ui.title(window), ui.size(window), frame(window), flush=True)
        ImageGrab.grab(frame(window)).save(out/f"{look}.png")
    finally:
        proc.kill()
