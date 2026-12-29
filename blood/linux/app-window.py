"""Run only in a private Xvfb. Uses the actual selection owner and window."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageChops
from Xlib import X, display

assert sys.platform == "linux" and os.getenv("SIMPLEMD_XVFB") == "1"
exe = Path(sys.argv[1]).resolve()
out = Path("build/linux-window")
out.mkdir(exist_ok=True, parents=True)
server = display.Display()
assert server.query_extension("MIT-SHM").present
note = """# The night ferry

The last boat leaves **North Pier** at eight. Take the path by the old mill and look for the blue gate.

## At the landing

- [x] Pick up the tickets
- [ ] Pack a light for the walk back
- [ ] Check the tide chart

> The bell rings twice before the ferry leaves. You can hear it from the bridge.

## Crossings

| Stop | Outward | Return |
| --- | ---: | ---: |
| North Pier | 18:30 | 20:10 |
| Birch Island | 18:55 | 19:45 |
| West Bank | 19:10 | 19:30 |

## Field notes

The crossing takes about twenty minutes. In June the swifts nest in the eaves of the shelter.

""" + "\n\n".join(
    f"### Day {i}\n\nNorth of the landing, a narrow path follows the shore. At low tide you can see the old ferry steps."
    for i in range(1, 14)
)


def run(*cmd, **kw):
    return subprocess.check_output(cmd, timeout=5, **kw)


def key(*keys):
    run("xdotool", "key", "--delay", "55", *keys)
    time.sleep(0.16)


def type_text(text):
    run("xdotool", "type", "--delay", "20", text)
    time.sleep(0.2)


def shot(name=None):
    time.sleep(0.22)
    geom = win.get_geometry()
    data = win.get_image(0, 0, geom.width, geom.height, X.ZPixmap, 0xFFFFFFFF)
    image = Image.frombytes("RGB", (geom.width, geom.height), data.data, "raw", "BGRX")
    if name:
        image.save(out / (name + ".png"))
    return image


def changed(a, b, min_pixels):
    count = sum(ImageChops.difference(a, b).convert("L").histogram()[16:])
    assert count > min_pixels, (count, min_pixels)


def copy():
    key("ctrl+c")
    return run("xclip", "-selection", "clipboard", "-out").decode()


def point(x, y):
    run("xdotool", "mousemove", "--window", wid, str(x * z), str(y * z))


def click(x, y):
    point(x, y)
    run("xdotool", "click", "1")
    time.sleep(0.16)


def title():
    return run("xdotool", "getwindowname", wid).decode()


for z, mode in [(1, "light"), (2, "light"), (1, "dark"), (2, "dark")]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "notes"
        root.mkdir()
        home = Path(tmp) / ".profile"
        home.mkdir()
        (home / "config").write_text(f"appearance = {mode}\ntab-style = top\n")
        path = root / "Night ferry.md"
        path.write_text(note)
        other = root / "Map.md"
        other.write_text("# Island map\n\nSouth landing.")
        (root / "Tides.md").write_text("# Tide tables\n\nWest Bank")
        env = dict(
            os.environ,
            HOME=str(home),
            SIMPLEMD_BLOOD_HOME=str(home),
            SIMPLEMD_BLOOD_SCALE=str(z),
            LANG="C.UTF-8",
        )
        proc = subprocess.Popen([exe, other, path], env=env)
        try:
            wid = run(
                "xdotool", "search", "--onlyvisible", "--sync", "--name", "SimpleMD Blood"
            ).splitlines()[0]
            win = server.create_resource_object("window", int(wid))
            run("xdotool", "windowfocus", "--sync", wid)
            time.sleep(0.45)
            print(z, mode, title(), flush=True)
            before = shot("read-" + mode if z == 2 else None)
            assert before.size == (860 * z, 700 * z)
            assert (before.getpixel((50 * z, 300 * z))[0] > 128) == (mode == "light")
            assert "/SYSV" in Path(f"/proc/{proc.pid}/maps").read_text()
            point(200, 120)
            run("xdotool", "mousedown", "1")
            point(306, 120)
            run("xdotool", "mouseup", "1")
            time.sleep(0.18)
            selection = copy()
            assert selection.strip() == "night", selection
            click(60, 180)
            point(500, 440)
            run("xdotool", "click", "--repeat", "3", "5")
            scrolled = shot()
            changed(before, scrolled, 12000)
            run("xdotool", "click", "--repeat", "3", "4")
            time.sleep(0.25)
            click(70, 48)
            assert "map" in title().lower()
            key("ctrl+Tab")
            assert "ferry" in title().lower()
            key("ctrl+f")
            type_text("North")
            found = shot("find" if z == 2 and mode == "light" else None)
            changed(before, found, 4500)
            key("Escape")
            key("ctrl+shift+o")
            type_text("Tides")
            quick = shot("quick" if z == 1 and mode == "dark" else None)
            changed(before, quick, 9000)
            key("Return")
            assert "tide" in title().lower(), title()
            key("ctrl+shift+Tab")
            assert "ferry" in title().lower(), title()
            key("ctrl+shift+p")
            type_text("Outline")
            palette = shot("palette" if z == 1 and mode == "light" else None)
            changed(before, palette, 9000)
            key("Return")
            outline = shot("outline" if z == 2 and mode == "dark" else None)
            changed(before, outline, 16000)
            key("ctrl+alt+shift+o")
            key("ctrl+alt+b")
            side = shot("tabs" if z == 1 and mode == "light" else None)
            changed(before, side, 12000)
            key("ctrl+alt+b")
            key("ctrl+comma")
            config = shot("settings" if z == 1 and mode == "dark" else None)
            changed(before, config, 15000)
            click(358, 136)
            time.sleep(.22)
            click(616, 208)
            key("Escape")
            assert "github" in (home / "config").read_text().lower()
            click(109, 16)
            menu = shot("menu" if z == 1 and mode == "light" else None)
            changed(before, menu, 5000)
            key("Escape")
            key("ctrl+alt+3", "ctrl+Home")
            type_text("Source ")
            shot("source" if z == 1 and mode == "dark" else None)
            key("ctrl+a")
            text = copy()
            assert text.startswith("Source # The night ferry"), text[:64]
            clip = subprocess.Popen(
                ["xclip", "-selection", "clipboard", "-in", "-loops", "1", "-quiet"],
                stdin=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            clip.stdin.write("Ferry 東京".encode())
            clip.stdin.close()
            time.sleep(0.12)
            key("ctrl+v")
            assert clip.wait(3) == 0
            key("ctrl+a")
            assert copy() == "Ferry 東京"
            key("ctrl+z", "ctrl+z", "ctrl+Home")
            key("ctrl+alt+1")
            key("End")
            type_text(" log")
            live = shot("live" if z == 2 and mode == "light" else None)
            key("ctrl+a")
            text = copy()
            assert "The night ferry log" in text, text[:48]
            key("ctrl+f")
            type_text("ferry")
            shot("editor-find" if z == 1 and mode == "light" else None)
            key("Escape")
            key("ctrl+a")
            assert "The night ferry log" in copy()
            run("xdotool", "windowsize", wid, str(720 * z), str(580 * z))
            assert shot().size == (720 * z, 580 * z)
            key("ctrl+s")
            time.sleep(0.5)
            assert path.read_text() == note.replace("# The night ferry", "# The night ferry log", 1) and proc.poll() is None
            print(
                "Window, scroll, tabs, Find, Quick, palette, outline, sidebar, settings, menu, editors, clipboard, save and resize passed",
                flush=True,
            )
        finally:
            proc.terminate()
            proc.wait(4)
            server.sync()
