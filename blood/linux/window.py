"""Compare a reader window with two independent headless renders."""
import subprocess
import sys
import time
from PIL import Image, ImageChops
from Xlib import X, display

mode = sys.argv[1]
top = Image.open(mode + ".png").convert("RGB")
down = Image.open(mode + "-down.png").convert("RGB")
assert top.size == down.size == (1280, 832)
paper = top.getpixel((0, 0))
assert min(paper) > 200 if mode == "light" else max(paper) < 50
# Text moves up by the requested 176 points. Leave out the scroll bar.
assert top.crop((0, 352, 1250, 832)).tobytes() == down.crop((0, 0, 1250, 480)).tobytes()
assert sum(ImageChops.difference(top, down).convert("L").histogram()[20:]) > 50000

screen = display.Display()
args = ["./reader", "--window"] + (["--dark"] if mode == "dark" else [])
with subprocess.Popen(args) as reader:
    try:
        wid = subprocess.check_output(["timeout", "10", "xdotool", "search", "--sync",
                                       "--onlyvisible", "--name", "^SimpleMD Blood$"]).splitlines()[0]
        win = screen.create_resource_object("window", int(wid))
        subprocess.run(["xdotool", "windowfocus", "--sync", wid], check=True)

        def expect(expected):
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                data = win.get_image(0, 0, *expected.size, X.ZPixmap, 0xffffffff)
                actual = Image.frombytes("RGB", expected.size, data.data, "raw", "BGRX")
                if actual.tobytes() == expected.tobytes():
                    return actual
                time.sleep(.05)
            raise AssertionError("X11 pixels differ from the headless page")

        expect(top).save(mode + "-window.png")
        for button, expected in [("5", down), ("4", top)]:
            subprocess.run(["xdotool", "click", "--window", wid, "--repeat", "2", button], check=True)
            frame = expect(expected)
            if button == "5":
                frame.save(mode + "-scrolled.png")
        subprocess.run(["xdotool", "keydown", "--window", wid, "Escape"], check=True)
        assert reader.wait(timeout=5) == 0
        print(mode, "X11 matches both PNGs and returns to the first pixel for pixel")
    finally:
        if reader.poll() is None:
            reader.kill()
