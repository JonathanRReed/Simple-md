"""Keyboard, mouse, clipboard and pictures of the whole screen, as a person has them. GitHub's machines only."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

assert os.environ.get("GITHUB_ACTIONS") == "true"
win, mac = sys.platform == "win32", sys.platform == "darwin"
linux = not win and not mac


def run(*args, limit=60, check=True):
    done = sp.run([str(a) for a in args], capture_output=True, text=True, timeout=limit, errors="replace")
    if check and done.returncode:
        raise RuntimeError(f"{args[0]}: {done.returncode} {(done.stdout+done.stderr)[-600:]}")
    return (done.stdout+done.stderr).strip()


if win:
    import ctypes
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"windows"))
    import window_input as ui
    from PIL import ImageGrab

    def keys(*names):
        ui.key(*[dict(cmd="ctrl", PageDown="next").get(n, n) for n in names])

    def write(text):
        for char in text:
            if char == "\n":
                ui.key("Return")
            else:
                batch = [ui.Input(1, ui.Payload(key=ui.Keyboard(0, ord(char), 4 | up, 0, 0))) for up in (0, 2)]
                ui.submit(batch)
            time.sleep(.03)

    def screen():
        return ImageGrab.grab().convert("RGB")

    def click(x, y):
        ui.api.SetCursorPos((int(x), int(y)))
        time.sleep(.1)
        ui.api.mouse_event(2, 0, 0, 0, 0)
        time.sleep(.06)
        ui.api.mouse_event(4, 0, 0, 0, 0)

    clipboard = ui.clipboard
elif mac:
    from PIL import Image
    HAND = os.environ["HAND"]
    CODES = dict(Return=36, Escape=53, Tab=48, Home=115, End=119, Down=125, Up=126, Left=123, Right=124, Delete=51, PageDown=121)

    def script(text):
        return run("osascript", "-e", 'tell application "System Events" to '+text, limit=20)

    def keys(*names):
        held = {"cmd": "command down", "ctrl": "control down", "alt": "option down", "shift": "shift down"}
        mods = ", ".join(held[n] for n in names if n in held)
        last = names[-1]
        act = f"key code {CODES[last]}" if last in CODES else "keystroke "+json.dumps(last)
        script(act+(f" using {{{mods}}}" if mods else ""))

    def write(text):
        for i, line in enumerate(text.split("\n")):
            if i:
                keys("Return")
            if line:
                script("keystroke "+json.dumps(line, ensure_ascii=False))

    def screen():
        path = os.environ["RUNNER_TEMP"]+"/screen.png"
        run("screencapture", "-x", "-C", path, limit=20)
        return Image.open(path).convert("RGB")

    def click(x, y):
        wide = int(run(HAND, "size").split()[0])
        scale = screen().width/wide
        run(HAND, "click", x/scale, y/scale)

    def clipboard(value=None):
        if value is None:
            return run("pbpaste")
        sp.run(["pbcopy"], input=value.encode(), check=True)
else:
    from PIL import Image

    def keys(*names):
        known = dict(cmd="ctrl", Return="Return", Delete="BackSpace", PageDown="Next", comma="comma")
        run("xdotool", "key", "--delay", 45, "+".join(known.get(n, n) for n in names))

    def write(text):
        for i, line in enumerate(text.split("\n")):
            if i:
                keys("Return")
            if line:
                run("xdotool", "type", "--delay", 25, line)

    def screen():
        path = os.environ["RUNNER_TEMP"]+"/screen.png"
        run("import", "-window", "root", path, limit=20)
        return Image.open(path).convert("RGB")

    def click(x, y):
        run("xdotool", "mousemove", int(x), int(y))
        time.sleep(.1)
        run("xdotool", "click", 1)

    def clipboard(value=None):
        if value is None:
            return run("xclip", "-selection", "clipboard", "-out", limit=5)
        sp.run(["xclip", "-selection", "clipboard", "-in"], input=value.encode(), check=True,
               stdout=sp.DEVNULL, stderr=sp.DEVNULL, timeout=5)


_reader = None


def read(image):
    """Every line of text on the picture with its box: (text, left, top, right, bottom)."""
    global _reader
    if _reader is None:
        from rapidocr_onnxruntime import RapidOCR
        _reader = RapidOCR()
    import numpy
    found, _ = _reader(numpy.array(image)[:, :, ::-1])
    return [(text, min(p[0] for p in box), min(p[1] for p in box), max(p[0] for p in box), max(p[1] for p in box))
            for box, text, _ in found or []]
