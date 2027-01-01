"""window_picture.py APP OUTDIR: one real window with its title bar, light and dark. GitHub only."""
from pathlib import Path
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from PIL import Image
import win32ui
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
SWP_NOSENDCHANGING, PW_RENDERFULLCONTENT, SPI_SETLOGICALDPIOVERRIDE = 0x400, 2, 0x9f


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


def whole(window):
    """The window as Windows draws it, title bar and the part below the screen included."""
    x, y, right, bottom = ui.gui.GetWindowRect(window)
    screen = win32ui.CreateDCFromHandle(ui.gui.GetDC(0))
    memory, bitmap = screen.CreateCompatibleDC(), win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(screen, right-x, bottom-y)
    memory.SelectObject(bitmap)
    assert ctypes.windll.user32.PrintWindow(ui.HWND(window), memory.GetSafeHdc(), PW_RENDERFULLCONTENT)
    image = Image.frombuffer("RGB", (right-x, bottom-y), bitmap.GetBitmapBits(True), "raw", "BGRX", 0, 1)
    left, top, edge, foot = frame(window)
    return image.crop((left-x, top-y, edge-x, foot-y))


ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))  # sizes below are real pixels, whatever Python itself asked for
# Windows' own scaling, so the title bar and the menus grow with the page. Steps above the recommended size.
ctypes.windll.user32.SystemParametersInfoW(SPI_SETLOGICALDPIOVERRIDE, 4, None, 1)
time.sleep(3)
for look in ("light", "dark"):
    root = Path(tempfile.mkdtemp())
    home = root/"home"
    home.mkdir()
    (home/"config").write_text(f"appearance={look}\nui-motion=off\n")
    note = root/"Today.md"
    note.write_bytes(NOTE.encode())
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home))
    proc = subprocess.Popen([exe, note], env=env)
    try:
        window = found(proc.pid)
        ui.focus(window)
        # This size is taller than the screen here. Windows only allows that unasked.
        for _ in range(2):
            x, y, right, bottom = ui.gui.GetWindowRect(window)
            left, top, edge, foot = frame(window)
            ui.gui.SetWindowPos(window, 0, -(left-x), -(top-y), WIDE+(right-x)-(edge-left), HIGH+(bottom-y)-(foot-top),
                                ui.con.SWP_NOZORDER | SWP_NOSENDCHANGING)
            time.sleep(1)
        time.sleep(2)
        print(look, ui.title(window), ui.size(window), frame(window), ctypes.windll.user32.GetDpiForWindow(ui.HWND(window)), flush=True)
        picture = whole(window)
        # The app only draws what is on the screen. The rest comes from the same window, moved up.
        screen = ctypes.windll.user32.GetSystemMetrics(1)
        x, y, _, _ = ui.gui.GetWindowRect(window)
        ui.gui.SetWindowPos(window, 0, x, y+screen-HIGH, 0, 0, ui.con.SWP_NOZORDER | ui.con.SWP_NOSIZE | SWP_NOSENDCHANGING)
        ui.gui.InvalidateRect(window, None, False)
        time.sleep(2)
        low = (0, HIGH-screen//2, WIDE, HIGH)
        picture.paste(whole(window).crop(low), low)
        picture.save(out/f"{look}.png")
    finally:
        proc.kill()
