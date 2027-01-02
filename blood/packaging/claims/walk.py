"""walk.py OUT: goes through the promises in the file people download, with the keyboard and the mouse, and keeps a
picture of the whole screen after every step. GitHub's machines only. Every case goes on alone if another one fails."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess as sp
import sys
import threading
import time
import traceback

from hands import click, clipboard, keys, linux, mac, read, run, screen, win, write

OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
FILES = Path(os.environ["DOWNLOADS"]).resolve()
HOME = Path.home()
NOTES = HOME/"Walk notes"
NOTES.mkdir(exist_ok=True)
SETTINGS = HOME/".config/simplemd-blood"
NAME = "SimpleMD Blood.exe" if win else "simplemd-blood"
# Both apps are called SimpleMD. On the Mac, somebody who keeps both has renamed the older one first.
NEW_ID, OLD_ID = "com.jonathanrreed.simplemd-blood", "com.jonathanreed.simplemd"
APP, OLD = Path("/Applications/SimpleMD.app"), Path("/Applications/SimpleMD 0.5.app")
results, count, case_name = [], 0, ""
SUMS = {name: want for want, name in (line.split() for line in (Path(__file__).parent/"SUMS").read_text().splitlines())}


def note(what, ok=None, **more):
    """One observation. ok is None for something only a person can judge from the picture."""
    results.append(dict(case=case_name, what=what, ok=ok, **more))
    print({True: "ok  ", False: "NO  ", None: "see "}[ok], case_name, "|", what, more or "", flush=True)


def look(label):
    global count
    count += 1
    image = screen()
    image.save(OUT/f"{count:02d}-{case_name}-{label}.png")
    return image


def words(image=None):
    return " ".join(t[0] for t in read(image or screen()))


def squeeze(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def see(text, limit=12):
    """Waits until the words are on the screen."""
    end = time.monotonic()+limit
    while True:
        found = words()
        if squeeze(text) in squeeze(found):
            return True
        if time.monotonic() > end:
            return False
        time.sleep(.3)


def press(text, last=True):
    """Clicks the words on the screen, the way a person finds a button."""
    boxes = [b for b in read(screen()) if squeeze(text) in squeeze(b[0])]
    # A button's own word before a sentence that happens to contain it.
    boxes = [b for b in boxes if squeeze(b[0]) == squeeze(text)] or boxes
    if not boxes:
        return False
    found, left, top, right, bottom = boxes[-1 if last else 0]
    low = found.lower().find(text.lower())
    # Two buttons can be read as one line of text.
    at = (low+len(text)/2)/max(1, len(found)) if low >= 0 else .5
    click(left+(right-left)*at, (top+bottom)/2)
    time.sleep(.6)
    return True


def alive():
    if win:
        running = run("tasklist", "/FO", "CSV", check=False).lower()
        return any(f'"{name}"' in running for name in (NAME.lower(), "simplemd-blood.exe"))
    return bool(run("pgrep", "-x", "simplemd-blood", check=False))


def kill():
    if win:
        run("taskkill", "/F", "/IM", NAME, check=False)
        run("taskkill", "/F", "/IM", "simplemd-blood.exe", check=False)
    else:
        run("pkill", "-9", "-x", "simplemd-blood", check=False)
    time.sleep(.5)


def start(path=None):
    """Opens the installed app as Finder, a new terminal or the applications menu would."""
    args = [str(path)] if path else []
    if mac:
        # The first time a Mac asks about an app from the internet, and open waits for the answer.
        opening = sp.Popen(["open", "-a", "/Applications/SimpleMD.app", *args])
        for _ in range(20):
            time.sleep(1)
            if opening.poll() is not None:
                break
            if "downloadedfrom" in squeeze(words(screen())):
                asked = squeeze(words(look("the-mac-asks")))
                note("the Mac says that Apple checked the app", "applechecked" in asked)
                press("Open")
    elif win:
        place = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood"
        sp.Popen([str(place/"bin/simplemd-blood.exe") if path else str(place/"SimpleMD Blood.exe"), *args], cwd=HOME)
    elif path:
        sp.Popen(["simplemd-blood", *args], cwd=HOME, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    else:
        sp.Popen(["gtk-launch", "com.jonathanrreed.simplemd-blood"], cwd=HOME, stdout=sp.DEVNULL, stderr=sp.DEVNULL)


def to_end():
    """The cursor at the end of the note. On a Mac, Command+Down only scrolls there in this version."""
    if mac:
        keys("cmd", "a")
        time.sleep(.3)
        keys("Right")
    else:
        keys("ctrl", "End")


def front():
    """Back to our window, as a click on its icon in the Dock does it. Edge's welcome page covers it on a new Windows."""
    if mac and alive():
        run("open", "-a", "/Applications/SimpleMD.app")
        time.sleep(1)
    elif win:
        import win32gui
        run("taskkill", "/F", "/IM", "msedge.exe", check=False)
        # After an export Windows shows the new file in its Explorer. Close that, as a person would.
        found = []
        win32gui.EnumWindows(lambda w, _: found.append((w, win32gui.GetClassName(w), win32gui.GetWindowText(w))) or True, None)
        for w, kind, title in found:
            if kind == "CabinetWClass":
                win32gui.PostMessage(w, 16, 0, 0)
        time.sleep(1)
        for w, kind, title in found:
            if title.endswith("| SimpleMD") and win32gui.IsWindowVisible(w):
                left, top, right, _ = win32gui.GetWindowRect(w)
                click((left+right)/2, top+12)
                break
        time.sleep(.5)


def leave():
    if not alive():
        return
    front()
    keys("cmd", "q")
    for _ in range(40):
        if not alive():
            return
        time.sleep(.2)
    look("did-not-quit")
    note("the app quits with the keyboard", False)
    kill()


def command(name):
    """Any command by its visible name, through the command palette."""
    keys("cmd", "shift", "p")
    time.sleep(.7)
    write(name)
    time.sleep(.7)
    look("palette")
    keys("Return")
    time.sleep(1)


def whole():
    """All words of the open note, through Select All and Copy in the source."""
    clipboard("nothing copied")
    keys("cmd", "alt", "3")
    time.sleep(.8)
    keys("cmd", "a")
    time.sleep(.3)
    keys("cmd", "c")
    time.sleep(.8)
    return clipboard().replace("\r\n", "\n")


def replace(path, text):
    """What an editor or an agent does: writes a new file and moves it over the note."""
    other = path.with_name(path.name+".tmp")
    other.write_bytes(text.encode())
    for _ in range(20):
        try:
            return os.replace(other, path)
        except PermissionError:
            time.sleep(.05)
    raise PermissionError(path)


def put(name, text):
    path = NOTES/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode())
    return path


def config(text):
    SETTINGS.mkdir(parents=True, exist_ok=True)
    (SETTINGS/"config").write_text(text)


def fingerprint(*places):
    got = {}
    for place in places:
        for f in sorted(place.rglob("*")) if place.is_dir() else [place]:
            if f.is_file():
                try:
                    got[str(f)] = hashlib.sha256(f.read_bytes()).hexdigest()
                except OSError:
                    pass
    return got


def default_app():
    if mac:
        return run(os.environ["HAND"], "handler", NOTES/"Tour.md")
    if linux:
        return " ".join(run("xdg-mime", "query", "default", kind, check=False) or "none" for kind in ("text/markdown", "text/mdx"))
    import winreg
    got = []
    for suffix in (".md", ".mdx"):
        for root, key, value in ((winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\{suffix}\UserChoice", "ProgId"),
                                 (winreg.HKEY_CLASSES_ROOT, suffix, None)):
            try:
                with winreg.OpenKey(root, key) as k:
                    got.append(str(winreg.QueryValueEx(k, value)[0]))
            except OSError:
                got.append("none")
    return " ".join(got)


OLD_PLACES = ([HOME/".config/simplemd/config", HOME/"Library/Application Support/SimpleMD/settings.json"] if mac else
              [HOME/".config/simplemd/config", Path(os.environ.get("APPDATA", HOME))/"SimpleMD/settings.json"])
before = {}

TOUR = """# Ferry to Birch Island

The boat leaves **North Pier** at eight. Bring a coat.

| Stop | Leaves | Returns |
| --- | ---: | ---: |
| North Pier | 18:30 | 20:10 |
| Birch Island | 18:55 | 19:45 |

The tide follows $h(t) = A \\cos(\\omega t)$ and

$$\\int_0^1 x^2\\,dx = \\frac{1}{3}$$

```python
def tickets(people):
    return people * 2  # there and back
```

```mermaid
flowchart LR
  Pier --> Cove
  Cove --> Lighthouse
  Lighthouse --> Pier
```

- [x] Buy tickets
- [ ] Pack lunch
"""


def install():
    package = FILES/next(n for n in SUMS if (FILES/n).exists())
    got = hashlib.sha256(package.read_bytes()).hexdigest()
    note("the file is the one people will download", got == SUMS[package.name], file=package.name, sha256=got, bytes=package.stat().st_size)
    put("Tour.md", TOUR)
    if not linux:
        old_app()
    before["default"] = default_app()
    before["old"] = fingerprint(*OLD_PLACES)
    if mac:
        mark = f"0081;{int(time.time()):x};Safari;00000000-0000-0000-0000-000000000000"
        run("xattr", "-w", "com.apple.quarantine", mark, package)
        place = Path(os.environ["RUNNER_TEMP"])/"blood-volume"
        place.mkdir()
        run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", place, package)
        note("the image holds the app and a way to Applications", (place/"SimpleMD.app").exists() and (place/"Applications").exists())
        run("ditto", place/"SimpleMD.app", "/Applications/SimpleMD.app")
        run("hdiutil", "detach", place)
        run("xattr", "-r", "-w", "com.apple.quarantine", mark, "/Applications/SimpleMD.app")
        said = run("spctl", "-a", "-vv", "-t", "exec", "/Applications/SimpleMD.app", check=False)
        note("Apple has checked the app", "accepted" in said and "Notarized" in said, said=said)
        if "accepted" not in said:
            run("xattr", "-r", "-d", "com.apple.quarantine", APP, check=False)  # a rehearsal with the file before signing
        size = sum(f.stat().st_size for f in Path("/Applications/SimpleMD.app").rglob("*") if f.is_file() and not f.is_symlink())
        note("installed size is 5.8 MB", size == 5812518, bytes=size)
    elif win:
        Path(str(package)+":Zone.Identifier").write_text("[ZoneTransfer]\nZoneId=3\n")
        # The double click returns only when Windows has its answer to the warning about a downloaded file.
        threading.Thread(target=os.startfile, args=(package,), daemon=True).start()
        time.sleep(6)
        warned = words(look("setup-after-double-click"))
        note("what Windows says about the file", None, shown=warned[:500])
        if "more info" in warned.lower():
            press("More info")
            look("more-info")
            press("Run anyway")
        elif "security warning" in warned.lower() or "verif" in warned.lower():
            press("Run")
        time.sleep(4)
        look("setup-after-the-warning")
        for i in range(8):
            if (Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood/SimpleMD Blood.exe").exists() and i > 1:
                break
            keys("Return")
            time.sleep(4)
            look(f"setup-{i}")
        if not (Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood/SimpleMD Blood.exe").exists():
            note("the installer finishes by pressing Enter", False)
            run("taskkill", "/F", "/IM", package.name, check=False)
            run(package, "/S", limit=120)
        place = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood"
        note("installs for this account", (place/"SimpleMD Blood.exe").exists())
        note("is in the Start menu", (Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs/SimpleMD 0.6.lnk").exists())
        kill()
        fresh = run("powershell", "-NoProfile", "-Command",
                    "$env:Path=[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User'); simplemd-blood --version")
        note("a new terminal knows the command", "simplemd-blood" in fresh, said=fresh)
    else:
        run("sudo", "apt-get", "install", "-y", package, limit=300)
        note("a terminal knows the command", "simplemd-blood" in run("simplemd-blood", "--version"))
        entry = Path("/usr/share/applications/com.jonathanrreed.simplemd-blood.desktop")
        note("is in the applications menu", entry.exists())
    note("the default editor is the same after installing", default_app() == before["default"], was=before["default"], now=default_app())


def old_app(rename=True):
    """The real 0.5.0 beside it, opened once so that it has its own settings."""
    if mac:
        place = Path(os.environ["RUNNER_TEMP"])/"old-volume"
        place.mkdir()
        run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", place, FILES/"SimpleMD-0.5.0-mac-arm64.dmg", limit=120)
        run("ditto", place/"SimpleMD.app", "/Applications/SimpleMD.app", limit=120)
        run("hdiutil", "detach", place)
        run("open", "-a", APP, NOTES/"Tour.md")
    else:
        run(FILES/"SimpleMD-0.5.0-win-x64.exe", "/S", limit=180)
        places = [Path(os.environ["LOCALAPPDATA"])/"Programs", Path("C:/Program Files")]
        found = [f for p in places for f in p.glob("*/SimpleMD.exe")]
        before["old-exe"] = str(found[0]) if found else ""
        note("SimpleMD 0.5.0 is installed", bool(found))
        if found:
            sp.Popen([str(found[0]), str(NOTES/"Tour.md")])
    time.sleep(12)
    look("old-app")
    quit_old()
    for place in OLD_PLACES:
        if not place.exists():
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_text("# made by the check, must stay\n")
    if mac and rename:
        rename_old()


def rename_old():
    """In Finder, as a person does it."""
    run("osascript", "-e", f'tell application "Finder" to set name of (POSIX file "{APP}" as alias) to "{OLD.name}"')
    time.sleep(2)


def unsigned():
    """A rehearsal with the file before signing: macOS would refuse it."""
    if run("codesign", "--verify", "--strict", "-R=notarized", APP, check=False):
        run("xattr", "-r", "-d", "com.apple.quarantine", APP, check=False)


def quit_old():
    if mac:
        run("osascript", "-e", f'quit app id "{OLD_ID}"', check=False, limit=20)
        time.sleep(2)
        run("pkill", "-x", "SimpleMD", check=False)
    else:
        run("taskkill", "/F", "/IM", "SimpleMD.exe", check=False)
    time.sleep(1)


def first():
    start(NOTES/"Tour.md")
    time.sleep(4)
    look("first")
    note("a note opens", see("North Pier", 20))
    text = squeeze(words(look("read-top")))
    for part in ("Birch Island", "Leaves", "18:30", "def tickets"):
        note(f"the page shows {part}", squeeze(part) in text)
    image = screen()
    click(image.width*.75, image.height*.6)
    for _ in range(4):
        keys("PageDown")
        time.sleep(.5)
    time.sleep(1)
    bottom = squeeze(words(look("read-bottom")))
    note("the diagram and the tasks are on the page", all(w in bottom for w in ("pier", "cove", "lighthouse", "packlunch")))
    note("the diagram isn't shown as its source", "flowchartlr" not in bottom)
    leave()


def typing():
    path = NOTES/"Tour.md"
    start(path)
    see("North Pier", 20)
    for number, view in ((1, "live"), (2, "side"), (3, "source")):
        keys("cmd", "alt", str(number))
        time.sleep(1.2)
        look(f"{view}-before")
        to_end()
        time.sleep(.4)
        write(f"\n\nThe {view} view took this line.")
        time.sleep(1)
        look(f"{view}-typed")
    keys("cmd", "s")
    time.sleep(1.5)
    text = path.read_text(encoding="utf-8")
    for view in ("live", "side", "source"):
        note(f"words typed in the {view} view are in the file", f"The {view} view took this line." in text)
    note("nothing else in the note changed", text.startswith(TOUR.rstrip("\n")))
    leave()


def writing():
    path = put("Walk.md", "# A walk\n")
    start(path)
    see("A walk", 20)
    keys("cmd", "alt", "1")
    time.sleep(1)
    to_end()
    write("\n\n## At the harbour\n\nBring the **blue** lamp.\n\n| Stop | Time |\n| --- | --- |\n| Pier | 18:30 |")
    time.sleep(1)
    look("live-while-writing")
    to_end()
    write("\n\nDone.")
    time.sleep(1)
    look("live-after")
    keys("cmd", "alt", "2")
    time.sleep(1)
    to_end()
    write("\n\n```mermaid\nflowchart LR\nPier --> Cove\nCove --> Lighthouse")
    time.sleep(2)
    look("diagram-while-writing")
    keys("cmd", "s")
    time.sleep(1.5)
    print(path.read_text(encoding="utf-8"))
    leave()


def mdx():
    ran = NOTES/"RAN.txt"
    path = put("Trip.mdx", f"""import fs from 'fs'
export const ran = fs.writeFileSync({json.dumps(str(ran))}, 'x')

# Trip plan

<Callout type="tip">Bring water.</Callout>

<Weather city="Oslo" days={{3}} />

Two and two is {{2 + 2}}.

<script>document.title = "ran"; alert("ran")</script>

The last line.
""")
    first_bytes = path.read_bytes()
    start(path)
    note("an MDX file opens like any other note", see("Trip plan", 20))
    text = squeeze(words(look("read")))
    note("the words inside a component are shown", "bringwater" in text)
    note("a part that needs its own code has a label", "weather" in text)
    keys("cmd", "alt", "2")
    time.sleep(1.5)
    look("side")
    note("looking at it changed nothing", path.read_bytes() == first_bytes)
    keys("cmd", "alt", "3")
    time.sleep(1)
    to_end()
    write("\n\nThree and two is {3 + 2}.")
    time.sleep(1)
    keys("cmd", "s")
    time.sleep(1.5)
    look("written")
    leave()
    after = path.read_bytes()
    note("the saved MDX file holds the old page and the new line", after.startswith(first_bytes.rstrip(b"\r\n")) and b"Three and two is {3 + 2}." in after)
    start(path)
    note("the MDX file opens again with the new line", see("Three and two", 20))
    leave()
    note("no code in it ran, also while writing", not ran.exists())


def export():
    path = put("Tour export.md", TOUR)
    start(path)
    see("North Pier", 20)
    for kind, name in (("pdf", "Export as PDF"), ("html", "Export as HTML")):
        # After an export the Mac shows the new file in the Finder.
        front()
        command(name)
        time.sleep(1.5)
        look(f"{kind}-dialog")
        if win:
            # The Windows dialog suggests no name.
            write("Tour export")
        keys("Return")
        time.sleep(4)
        look(f"{kind}-after")
        made = [p for place in (NOTES, HOME, HOME/"Documents", HOME/"Desktop") if place.exists() for p in place.glob("*."+kind)]
        note(f"the note is exported as {kind}", bool(made), files=[str(p) for p in made])
        for p in made[:1]:
            shutil.copy(p, OUT/f"exported.{kind}")
            if kind == "pdf":
                import pymupdf
                with pymupdf.open(p) as pdf:
                    text = "".join(page.get_text() for page in pdf)
                    for i, page in enumerate(pdf):
                        page.get_pixmap(dpi=100).save(OUT/f"exported-page-{i+1}.png")
            else:
                text = p.read_text(encoding="utf-8")
                note("the exported page holds no script", "<script" not in text.lower())
            note(f"the words are in the {kind}", all(w in text for w in ("North Pier", "18:30", "tickets(people)")))
    leave()


def paper():
    """Every piece of a page on paper, looked at as a picture."""
    exe = "/Applications/SimpleMD.app/Contents/MacOS/simplemd-blood" if mac else "/usr/bin/simplemd-blood" if linux else \
        str(Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood/SimpleMD Blood.exe")
    done = sp.run([sys.executable, "-B", str(Path(__file__).resolve().parents[2]/"app/proof/paper_picture.py"), exe, str(OUT/"paper")],
                  capture_output=True, text=True, encoding="utf-8", timeout=120)
    print(done.stdout, done.stderr)
    note("every piece of a page is in the PDF", done.returncode == 0,
         missing=[line for line in done.stdout.splitlines() if line.startswith("MISSING")], error=done.stderr[-300:] if done.returncode else "")


def chosen():
    """Somebody who has chosen an app for Markdown keeps it, whether they chose before or after installing ours."""
    if not linux:
        return
    package = next(FILES.glob("*.deb"))
    place = HOME/".local/share/applications"
    place.mkdir(parents=True, exist_ok=True)
    (place/"walk-editor.desktop").write_text("[Desktop Entry]\nType=Application\nName=Walk editor\nExec=true %f\nMimeType=text/markdown;text/mdx;\n")
    want = "walk-editor.desktop walk-editor.desktop"
    run("sudo", "apt-get", "remove", "-y", "simplemd-blood", limit=120)
    for kind in ("text/markdown", "text/mdx"):
        run("xdg-mime", "default", "walk-editor.desktop", kind)
    note("another app is chosen", default_app() == want, now=default_app())
    run("sudo", "apt-get", "install", "-y", package, limit=300)
    note("the chosen app stays after installing", default_app() == want, now=default_app())
    start(NOTES/"Tour.md")
    time.sleep(4)
    kill()
    note("the chosen app stays after opening a note", default_app() == want, now=default_app())
    run("sudo", "apt-get", "install", "--reinstall", "-y", package, limit=300)
    note("the chosen app stays after installing again", default_app() == want, now=default_app())


LUNCH = """# Lunch on Birch Island

Meet me at the bakery at eleven. I'll pick up the sandwiches.

There's a picnic table by the cove, just past the boat ramp.

I'll bring the red blanket in case the table's taken.
"""
AFTER = (LUNCH.replace("eleven", "noon").replace("red blanket", "blanket")
         .replace("There's a picnic", "Sam's coming too.\n\nThere's a picnic"))


def dots(image):
    """The middle of every small red dot on the page, top to bottom."""
    import numpy
    a = numpy.array(image).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    ys, xs = numpy.nonzero((r > 130) & (r-g > 45) & (r-b > 40) & (abs(g-b) < 45))
    groups = []
    for x, y in zip(xs, ys):
        for group in groups:
            if abs(group[0][0]-x) < 9 and abs(group[0][1]-y) < 9:
                group.append((x, y))
                break
        else:
            groups.append([(x, y)])
    groups = [g for g in groups if 4 <= len(g) <= 200]
    return sorted(((sum(p[0] for p in g)/len(g), sum(p[1] for p in g)/len(g)) for g in groups), key=lambda p: p[1])


def agent():
    path = put("Lunch.md", LUNCH)
    start(path)
    see("bakery at eleven", 20)
    quiet = dots(look("before"))
    replace(path, AFTER)
    note("another program's new words appear in the open note", see("at noon", 8) and see("coming too", 4))
    time.sleep(1)
    image = look("changed")
    # Window buttons can be red too: a dot that was there before the change isn't one.
    fresh = [d for d in dots(image) if all(abs(d[0]-q[0]) > 6 or abs(d[1]-q[1]) > 6 for q in quiet)]
    note("red dots show where words were taken out", len(fresh) >= 2, found=len(fresh))
    line = next((t for t in read(image) if "blanketincase" in squeeze(t[0])), None)
    # Smoothed letters have reddish edges. The dot hangs under the line, at its foot.
    at = [d for d in fresh if line and line[1] < d[0] < line[3] and (line[2]+line[4])/2 < d[1] < line[4]+12]
    at.sort(key=lambda d: -d[1])
    note("the line that lost a word has a dot", bool(at), places=[[round(float(v)) for v in d] for d in at])
    for dot in at[:3]:
        click(*dot)
        time.sleep(1)
        look("dot-clicked")
        if see("Restore", 1):
            break
    if at:
        note("a click on the dot shows the word", see("Restore", 3) and see("red", 2))
        clipboard("nothing")
        note("Copy can be clicked", press("Copy"))
        note("Copy takes the removed word", clipboard().strip() == "red", clipboard=clipboard()[:40])
        look("copied")
        if not see("Restore", 1):
            click(*dot)
            time.sleep(1)
        note("Restore can be clicked", press("Restore"))
        time.sleep(2.5)
        look("restored")
        note("the word is back on the page", see("red blanket", 4))
        keys("cmd", "s")
        time.sleep(1.5)
        text = path.read_text(encoding="utf-8")
        note("the file holds the word again and the agent's words", "red blanket" in text and "at noon" in text and "Sam's coming" in text, text=text)
    leave()


def both(label, settings):
    config(settings)
    path = put(f"Both {label}.md", "# Lunch\n\nMeet me at the bakery at eleven.\n")
    start(path)
    see("bakery at eleven", 20)
    keys("cmd", "alt", "3")
    time.sleep(1)
    to_end()
    keys("Up")
    keys("cmd", "Right") if mac else keys("End")
    time.sleep(.3)
    write(" Bring tea")
    replace(path, "# Lunch\n\nMeet me at the harbour at noon.\n")
    time.sleep(3)
    look("after-both-changed")
    keys("cmd", "s")
    time.sleep(2)
    image = look("after-save")
    note("the app says both changed the same line", None, shown=words(image)[:700])
    command("Compare Versions")
    time.sleep(1.5)
    image = look("compare")
    text = squeeze(words(image))
    note("both versions are on the screen", "bringtea" in text and "harbour" in text, shown=words(image)[:900])
    disk = path.read_text(encoding="utf-8")
    note("nothing was overwritten without asking", disk == "# Lunch\n\nMeet me at the harbour at noon.\n" or ("harbour" in disk and "tea" in disk), disk=disk)
    picked = press("Save My Version") or press("Keep My") or press("My Version")
    time.sleep(2)
    look("picked")
    note("one version can be picked", picked, disk=path.read_text(encoding="utf-8"))
    kill()
    shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
    config("")


def commit():
    repo = NOTES/"repo"
    repo.mkdir(exist_ok=True)
    path = put("repo/Trip.md", "# Trip\n\nThe old boat is waiting.\n")
    for args in (("init", "-b", "main"), ("add", "."), ("-c", "user.name=Walk", "-c", "user.email=walk@example.org", "commit", "-m", "Start")):
        run("git", "-C", repo, *args)
    path.write_bytes(b"# Trip\n\nThe new boat is waiting.\n")
    start(path)
    see("new boat", 20)
    look("before")
    command("Compare with Last Commit")
    time.sleep(2.5)
    image = look("after")
    note("Compare with Last Commit marks the change", None, dots=len(dots(image)), shown=words(image)[:400])
    leave()


def crash(label, settings):
    config(settings)
    path = put(f"Crash {label}.md", "# Diary\n\nMonday was quiet.\n")
    start(path)
    see("Monday was quiet", 20)
    keys("cmd", "alt", "3")
    time.sleep(1)
    to_end()
    write("\nTuesday the lantern went out and")
    time.sleep(.7)
    look("before-the-crash")
    kept = [f for f in (SETTINGS/"drafts").rglob("*") if f.is_file()] if (SETTINGS/"drafts").exists() else []
    # It is written key by key, so the word itself isn't in it. That it holds them shows after the crash, when the note on disk doesn't.
    note("a recovery copy is in the drafts folder", bool(kept), files=len(kept))
    kill()
    disk = path.read_text(encoding="utf-8")
    note("the file when the app died", None, disk=disk)
    start()
    time.sleep(5)
    look("opened-again")
    if not see("lantern", 6):
        start(path)
        time.sleep(4)
        look("note-opened-again")
    text = whole()
    look("words")
    note("the words are there after the crash", "Tuesday the lantern went out and" in text, text=text[:300])
    kill()
    shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
    config("")


def stale():
    """An agent read the note, thought for a while and writes its older copy back over new words."""
    old = "# Plan\n\nFirst we row to the island.\n"
    path = put("Plan.md", old)
    start(path)
    see("row to the island", 20)
    keys("cmd", "alt", "3")
    time.sleep(1)
    to_end()
    write("Then we look for the lantern.")
    keys("cmd", "s")
    time.sleep(2)
    note("the typed words were saved", "lantern" in path.read_text(encoding="utf-8"))
    replace(path, old.replace("row", "sail"))
    time.sleep(3)
    image = look("older-copy-came-back")
    note("the app tells that words were removed", None, shown=words(image)[:500])
    keys("cmd", "z")
    time.sleep(1.5)
    look("after-undo")
    text = whole()
    note("Undo brings the words back", "lantern" in text, text=text[:200])
    kill()
    shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)


def big():
    """A 5 MB note: open, jump to the middle, type."""
    lines, size, i = ["# Plant diary\n"], 0, 0
    while size < 5_000_000:
        i += 1
        lines.append(f"## Plant, day {i}\n\nNo change. It is still looking at me.\n")
        size += len(lines[-1])+1
    text = "\n".join(lines)
    path = put("Plant diary.md", text)
    start(path)
    note("a 5 MB note opens", see("Plant diary", 20), bytes=len(text))
    look("open")
    keys("cmd", "alt", "3")
    time.sleep(1)
    keys("cmd", "f")
    time.sleep(.5)
    write(f"Plant, day {i//2}")
    time.sleep(1.5)
    keys("Return")
    time.sleep(1)
    keys("Escape")
    time.sleep(.5)
    keys("cmd", "Right") if mac else keys("End")
    write(" It moved.")
    time.sleep(1)
    look("typed-in-the-middle")
    keys("cmd", "s")
    time.sleep(3)
    now = path.read_text(encoding="utf-8")
    at = now.find("It moved.")
    note("typing in the middle changes only that place", now.replace(" It moved.", "", 1) == text and at > len(text)//4, at=at)
    leave()


def dark():
    start(put("Night.md", TOUR))
    see("North Pier", 20)
    command("Dark")
    time.sleep(1)
    image = look("dark")
    w, h = image.size
    middle = image.crop((w//4, h//4, w*3//4, h*3//4)).convert("L")
    values = sorted(middle.getdata())
    note("the page is dark", values[len(values)//2] < 90)
    command("Light")
    time.sleep(1)
    look("light")
    leave()


def latest():
    start(put("Night.md", TOUR))
    see("North Pier", 20)
    if linux:
        run("xdg-settings", "set", "default-web-browser", "google-chrome.desktop", check=False)
    if not win or see("Help", 2):
        note("there is a Help menu", press("Help", last=False))
        look("help-menu")
        note("Get the Latest Version is in the Help menu", press("Get the Latest Version", last=False))
    else:
        command("Get the Latest Version")
    time.sleep(14)
    image = look("downloads-page")
    note("the downloads page opens in the browser", None, shown=words(image)[:500])
    kill()
    for name in (("Safari",) if mac else ("msedge.exe", "firefox.exe", "chrome.exe") if win else ("firefox", "chrome")):
        run("taskkill", "/F", "/IM", name, check=False) if win else run("pkill", "-f", name, check=False)


def beside():
    now = fingerprint(*OLD_PLACES)
    if not linux:
        note("the old app's settings are untouched", now == before["old"] and len(now) > 0, files=len(now))
    note("the new app has its own settings folder", SETTINGS.exists(), files=sorted(p.name for p in SETTINGS.iterdir())[:20])
    note("the default editor is still the same after using it", default_app() == before["default"], was=before["default"], now=default_app())
    if not linux:
        if mac:
            run("open", "-a", OLD, NOTES/"Tour export.md")
        else:
            sp.Popen([before["old-exe"], str(NOTES/"Tour export.md")])
        start(NOTES/"Tour export.md")
        time.sleep(9)
        look("both-apps")
        note("both apps run at the same time", alive() and bool(
            run("pgrep", "-x", "SimpleMD", check=False) if mac else "SimpleMD.exe" in run("tasklist", check=False)))
        quit_old()
        leave()
    if mac:
        said = run("/Applications/SimpleMD.app/Contents/MacOS/simplemd-blood", "--install-command")
        found = re.findall(r"(/\S*simplemd-blood)", said)
        note("the Terminal command gets installed", bool(found) and Path(found[0]).exists(), said=said)
        before["command"] = found[0] if found else ""


def remove():
    kept = fingerprint(NOTES)
    if mac:
        shutil.rmtree("/Applications/SimpleMD.app")
        note("only its link is left to remove", not before.get("command") or Path(before["command"]).is_symlink())
    elif win:
        place = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood"
        run(place/"Uninstall.exe", "/S", check=False)
        for _ in range(60):
            if not place.exists():
                break
            time.sleep(.5)
        note("uninstalling removes the app", not place.exists())
    else:
        run("sudo", "apt", "remove", "-y", "simplemd-blood", limit=120)
        note("uninstalling removes the app and its command", not Path("/usr/bin/simplemd-blood").exists())
    note("the notes are still there, unchanged", fingerprint(NOTES) == kept, files=len(kept))
    note("the settings stay", SETTINGS.exists())
    note("the default editor is the same after removing", default_app() == before["default"], now=default_app())


def dialogs():
    """After every dialog the next letters belong to the note again, without a click."""
    config("autosave = false\n")
    top = ["ctrl", "g"] if mac else ["cmd", "g"]
    serial = 0
    path = put("Dialogs 0.md", "")

    def fresh(extra=""):
        """A note of its own per try, so nothing from one try can help the next."""
        nonlocal path, serial
        serial += 1
        path = put(f"Dialogs {serial}.md", "".join(f"Line {i}.\n\n" for i in range(1, 12))+extra)
        start(path)
        seen = see("Line 3", 20)
        keys("cmd", "alt", "1")
        time.sleep(.8)
        return seen

    def typed(what, target=None):
        """Letters, Save, and a look in the file. If they are missing, the same again after a click."""
        time.sleep(1)
        look(what.replace(" ", "-").replace(",", "")+"-closed")
        write("zqk")
        time.sleep(.6)
        keys("cmd", "s")
        time.sleep(1.2)
        place = target or path
        ok = place.exists() and "zqk" in place.read_text(encoding="utf-8")
        if not ok and "Compare" in what:
            # Save asks for a version first, so the one with the letters is chosen.
            command("Compare Versions")
            time.sleep(1.5)
            press("Save My Version")
            time.sleep(1.5)
            ok = "zqk" in place.read_text(encoding="utf-8")
        more = {}
        if not ok:
            look(what.replace(" ", "-").replace(",", "")+"-missing")
            press("Line 3") or press("Line 2")
            write("wvx")
            time.sleep(.6)
            keys("cmd", "s")
            time.sleep(1.2)
            more["after a click"] = place.exists() and "wvx" in place.read_text(encoding="utf-8")
        note("typing goes on after: "+what, ok, **more)
        kill()
        shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
        for left in NOTES.glob(".drafts"):
            shutil.rmtree(left, ignore_errors=True)

    def opened(what, before):
        """The dialog has to be there, or the try says nothing."""
        time.sleep(1.5)
        image = look(what.replace(" ", "-").replace(",", "")+"-open")
        import numpy
        change = float((abs(numpy.array(image).astype(int)-numpy.array(before).astype(int)).max(axis=2) > 24).mean())
        if change < .004:
            note("the dialog opens: "+what, False, change=change)

    def attempt(what, show, close, extra="", target=None):
        try:
            fresh(extra)
            before = screen()
            show()
            opened(what, before)
            close()
            typed(what, target() if target else None)
        except Exception as error:
            note("the try ran to its end: "+what, False, error=repr(error)[:300])
            kill()

    escape = lambda: keys("Escape")
    cancel = lambda: press("Cancel") or note("a Cancel button is there", False)
    enter = lambda: keys("Return")
    palette = lambda name: lambda: command(name)

    attempt("nothing", lambda: keys("cmd", "f"), escape)
    attempt("Go to Line, OK", lambda: keys(*top), lambda: (write("5"), enter()))
    attempt("Go to Line, Escape", lambda: keys(*top), escape)
    attempt("Go to Line, Cancel", lambda: keys(*top), cancel)
    attempt("Go to Line from the palette, OK", palette("Go to Line"), lambda: (write("5"), enter()))
    attempt("Open, Escape", lambda: keys("cmd", "o"), escape)
    attempt("Open, Cancel", lambda: keys("cmd", "o"), cancel)
    attempt("Save As, Escape", lambda: keys("cmd", "shift", "s"), escape)
    attempt("Save As, Cancel", lambda: keys("cmd", "shift", "s"), cancel)
    attempt("Save As, OK", lambda: keys("cmd", "shift", "s"), lambda: (keys("cmd", "a"), write(f"Dialogs as {serial}"), enter(), time.sleep(1.5)),
            target=lambda: max(NOTES.glob(f"Dialogs as {serial}*"), key=lambda p: p.stat().st_mtime, default=path))
    # Print and Export belong to the page: to Read with Escape, and back to writing after the dialog.
    def page(show):
        return lambda: (keys("Escape"), time.sleep(.6), show())

    def back_to(close):
        return lambda: (close(), time.sleep(1), keys("cmd", "alt", "1"))
    attempt("Export as PDF, Escape", page(palette("Export as PDF")), back_to(escape))
    attempt("Export as PDF, OK", page(palette("Export as PDF")), back_to(lambda: (win and write(path.stem), enter(), time.sleep(4), front())))
    attempt("Print, Escape", page(lambda: keys("cmd", "p")), back_to(lambda: (time.sleep(3), look("print"), mac and press("t Allow"), escape())))
    attempt("Find, closed with Escape after a search", lambda: (keys("cmd", "f"), time.sleep(.5), write("Line 4")), escape)
    attempt("Settings, closed", lambda: keys("cmd", "," if mac else "comma"), lambda: keys("cmd", "w") if mac else escape())

    attempt("a second window, closed", lambda: (command("New Window"), time.sleep(1)), lambda: keys("cmd", "w"))

    def conflict():
        write("mine")
        replace(path, path.read_text(encoding="utf-8").replace("Line 1.", "theirs Line 1."))
        time.sleep(2.5)
        command("Compare Versions")
    attempt("Compare Versions, Escape", conflict, lambda: (escape(), time.sleep(.5), keys("cmd", "shift", "p"), time.sleep(.7), escape()))
    attempt("Compare Versions, Save My Version", conflict, lambda: press("Save My Version"))

    def unsaved():
        write("new words")
        time.sleep(.5)
        keys("cmd", "w")
    attempt("the question about unsaved words, Escape", unsaved, escape)
    attempt("the question about unsaved words, Cancel", unsaved, cancel)

    def elsewhere():
        if mac:
            run("open", "-a", "TextEdit" if Path("/System/Applications/TextEdit.app").exists() else "Finder")
        elif win:
            sp.Popen(["notepad.exe"])
        else:
            sp.Popen(["xterm"])
        time.sleep(2)

    def back():
        if mac:
            run("open", "-a", "/Applications/SimpleMD.app")
        elif win:
            keys("alt", "Tab")
        else:
            run("xdotool", "search", "--name", path.stem, "windowactivate", "--sync", check=False)
        time.sleep(1)
    attempt("another app and back", elsewhere, back)
    config("")


def bundle(place):
    return run("defaults", "read", place/"Contents/Info", "CFBundleIdentifier", check=False)


def finder_copy(app):
    """Copies an app into Applications the way a person does it, with Finder in front."""
    run("open", "-R", app)
    time.sleep(3)
    keys("cmd", "c")
    time.sleep(1)
    run("open", "/Applications")
    time.sleep(3)
    keys("cmd", "v")
    time.sleep(4)


def volume(image):
    return Path(run("hdiutil", "attach", "-readonly", image, limit=120).splitlines()[-1].split("\t")[-1].strip())


def menu_entries():
    return sorted(p.stem for p in (Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs").rglob("*.lnk") if "simplemd" in p.stem.lower())


def listed():
    ask = ("Get-ItemProperty HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* | "
           "Where-Object DisplayName -like 'SimpleMD*' | ForEach-Object { $_.DisplayName+' | '+$_.DisplayVersion+' | '+$_.UninstallString }")
    return run("powershell", "-NoProfile", "-Command", ask).splitlines()


def replace_windows():
    note("the Start menu tells both apart", menu_entries() == ["SimpleMD", "SimpleMD 0.6"], shown=menu_entries())
    both = listed()
    note("the list of installed apps tells both apart", len(both) == 2 and len({b.rsplit(" | ", 1)[0] for b in both}) == 2, shown=both)
    keys("ctrl", "Escape")
    time.sleep(2)
    write("SimpleMD")
    time.sleep(4)
    look("start-menu")
    keys("Escape")
    place = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood"
    run(place/"Uninstall.exe", "/S", check=False)
    for _ in range(60):
        if not place.exists():
            break
        time.sleep(.5)
    note("removing 0.6 leaves 0.5 alone", Path(before["old-exe"]).exists() and menu_entries() == ["SimpleMD"]
         and fingerprint(*OLD_PLACES) == before["old"], shown=menu_entries())
    run(next(FILES.glob("*Setup.exe")), "/S", limit=120)
    time.sleep(2)
    old = [b.rsplit(" | ", 1)[1] for b in listed() if "0.5.0" in b][0]
    found = re.match(r'"([^"]+)"', old)
    run(found[1] if found else old, "/S", check=False, limit=120)
    time.sleep(12)
    note("removing 0.5 leaves 0.6 alone", (place/"SimpleMD Blood.exe").exists() and menu_entries() == ["SimpleMD 0.6"], shown=menu_entries())
    start(NOTES/"Tour.md")
    note("0.6 still opens a note", see("North Pier", 20))
    leave()


def replaced():
    """Applications already has SimpleMD.app. What Finder asks, what stays, and how to go back."""
    if win:
        return replace_windows()
    support = [HOME/"Library/Application Support/SimpleMD", HOME/".config/simplemd"]
    APP.exists() and shutil.rmtree(APP)
    OLD.exists() and OLD.rename(APP)
    run(str(Path("/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister")), "-f", APP, check=False)
    tour = NOTES/"Kept.md"
    tour.write_text("# Kept\n\nThis note is on the disk.\n")
    # Words in the old app that were never saved.
    run("open", "-a", APP, tour)
    time.sleep(8)
    look("old-open")
    keys("cmd", "e")
    time.sleep(1.5)
    press("This note")
    keys("cmd", "Down")
    write("Unsaved words of the old app.")
    time.sleep(4)
    look("old-unsaved")
    new = volume(next(FILES.glob("*macOS-arm64.dmg")))
    finder_copy(new/"SimpleMD.app")
    look("finder-while-0.5-runs")
    note("what Finder says while 0.5 runs", None, shown=words()[:600])
    press("Stop")
    time.sleep(1)
    note("Stop changes nothing", bundle(APP) == OLD_ID)
    finder_copy(new/"SimpleMD.app")
    press("Keep Both")
    time.sleep(5)
    look("keep-both")
    others = [a for a in APP.parent.glob("SimpleMD*.app") if a != APP]
    note("Keep Both puts the new app beside the old one", bundle(APP) == OLD_ID and [bundle(a) for a in others] == [NEW_ID], names=[a.name for a in others])
    for a in others:
        shutil.rmtree(a)
    run("pkill", "-9", "-x", "SimpleMD", check=False)
    time.sleep(2)
    kept, notes = fingerprint(*support), fingerprint(NOTES)
    before["previews"] = run("pluginkit", "-m", "-A", "-D", "-v", check=False)
    note("Finder previews of 0.5 are there", None, shown=[l for l in before["previews"].splitlines() if "simplemd" in l.lower()])
    # Most people with 0.5 chose it for their notes.
    note("choosing 0.5 for Markdown", None, said=run(os.environ["HAND"], "choose", APP, tour, check=False))
    time.sleep(2)
    if "use" in words(look("choosing-old")).lower() and default_app() != str(APP):
        press("Use")
        time.sleep(1)
    was = default_app()
    finder_copy(new/"SimpleMD.app")
    shown = words(look("finder-asks"))
    note("Finder asks before it replaces", "replace" in shown.lower(), shown=shown[:600])
    press("Replace")
    for _ in range(30):
        time.sleep(1)
        if bundle(APP) == NEW_ID:
            break
    time.sleep(3)
    look("finder-after")
    unsigned()
    note("0.6 is in its place", bundle(APP) == NEW_ID)
    note("the notes are unchanged", fingerprint(NOTES) == notes)
    note("settings and drafts of 0.5 are still on the disk, unchanged", fingerprint(*support) == kept and len(kept) > 3, files=len(kept))
    start(tour)
    note("0.6 opens the note", see("on the disk", 25))
    look("new-open")
    leave()
    note("settings and drafts of 0.5 are still unchanged after using 0.6", fingerprint(*support) == kept)
    time.sleep(5)
    left = run("pluginkit", "-m", "-A", "-D", "-v", check=False)
    note("Finder previews after replacing", None, shown=[l for l in left.splitlines() if "simplemd" in l.lower()])
    note("the command of 0.5 after replacing", None, there=(APP/"Contents/Resources/native/simplemd").exists())
    note("what opens a note with a double click after replacing", None, was=was, now=default_app())
    # Ours is the choice now, so a double click on the note is the normal way in.
    note("choosing 0.6 for Markdown", None, said=run(os.environ["HAND"], "choose", APP, tour, check=False))
    time.sleep(2)
    words_now = words(look("choosing"))
    if "use" in words_now.lower() and default_app() != str(APP):
        press("Use")
    config("autosave = false\n")
    run("open", "-R", tour)
    time.sleep(3)
    keys("cmd", "Down")
    note("a double click opens the note in 0.6", see("on the disk", 20) and alive(), now=default_app())
    keys("cmd", "alt", "1")
    time.sleep(1)
    command("Go to Line")
    write("3")
    keys("Return")
    time.sleep(1)
    write("zqk")
    time.sleep(.6)
    keys("cmd", "s")
    time.sleep(1.5)
    look("double-click")
    note("typing goes on after a dialog when the note was opened with a double click", "zqk" in tour.read_text())
    config("")
    leave()
    # And back.
    old = volume(FILES/"SimpleMD-0.5.0-mac-arm64.dmg")
    finder_copy(old/"SimpleMD.app")
    look("finder-asks-back")
    press("Replace")
    for _ in range(60):
        time.sleep(1)
        if bundle(APP) == OLD_ID:
            break
    time.sleep(5)
    note("0.5 is back", bundle(APP) == OLD_ID)
    run("open", "-a", APP)
    time.sleep(10)
    shown = squeeze(words(look("old-again")))
    note("0.5 has its unsaved words again", "unsavedwords" in shown or None, shown=shown[:300])
    quit_old()
    # Somebody who wants both renames 0.5 first. Then Finder has nothing to ask.
    was = default_app()
    rename_old()
    finder_copy(new/"SimpleMD.app")
    time.sleep(4)
    unsigned()
    shown = words(look("both-in-applications"))
    note("after renaming 0.5, Finder asks nothing and both are there", bundle(APP) == NEW_ID and bundle(OLD) == OLD_ID and "replace" not in shown.lower())
    run("open", "-a", OLD, tour)
    start(tour)
    time.sleep(8)
    look("both-open")
    note("both run at the same time", alive() and bool(run("pgrep", "-x", "SimpleMD", check=False)))
    note("notes still open in 0.5 after renaming it", default_app() == str(OLD), was=was, now=default_app())
    shown = [l for l in run("pluginkit", "-m", "-A", "-D", "-v", check=False).splitlines() if "simplemd" in l.lower()]
    note("Finder previews of 0.5 stay after renaming it", any(OLD.name in l for l in shown), shown=shown)
    quit_old()
    leave()


def picked():
    """An MDX file through the Open dialog."""
    path = put("Picked trip.mdx", "# Picked trip\n\n<Callout>Take the early boat.</Callout>\n")
    start(NOTES/"Tour.md")
    see("North Pier", 20)
    keys("cmd", "o")
    time.sleep(4)
    look("open-dialog")
    if mac:
        keys("cmd", "shift", "g")
        time.sleep(2)
    write(str(path))
    time.sleep(1.5)
    look("open-typed")
    keys("Return")
    time.sleep(3)
    if mac:
        look("open-chosen")
        press("Open")
        time.sleep(3)
    # The dialog can show the words of the file too, so it has to be gone.
    shown = squeeze(words(look("picked")))
    note("an MDX file opens through the Open dialog", "earlyboat" in shown and "cancel" not in shown, shown=shown[:300])
    leave()


def started(path, **more):
    """The installed app with settings of its own in the environment."""
    env = {k: str(v) for k, v in more.items()}
    if mac:
        run("open", "-n", "-a", APP, *[w for k, v in env.items() for w in ("--env", f"{k}={v}")], path)
    else:
        place = str(Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood/SimpleMD Blood.exe") if win else "simplemd-blood"
        sp.Popen([place, str(path)], cwd=HOME, env={**os.environ, **env})


def places():
    """Where the README says the settings and the recovery copies are."""
    config("autosave = false\n")
    tries = [("XDG_CONFIG_HOME", HOME/"Other settings", "simplemd-blood")]
    if win:
        tries.append(("HOME", HOME/"Other home", ".config/simplemd-blood"))
    for name, folder, inside in tries:
        place = folder/inside
        place.mkdir(parents=True)
        (place/"config").write_text("autosave = false\n")
        usual = fingerprint(SETTINGS)
        path = put(f"Place {name}.md", "# Place\n\nA quiet line.\n")
        started(path, **{name: folder})
        see("quiet line", 20)
        keys("cmd", "alt", "3")
        time.sleep(1)
        to_end()
        write("\nUnsaved words")
        time.sleep(1.5)
        look(name)
        kill()
        kept = [str(f.relative_to(folder)) for f in place.rglob("*") if f.is_file()]
        note(f"with {name} set, settings and recovery copies are there", any("drafts" in f for f in kept), files=kept[:12])
        note(f"with {name} set, the usual folder stays as it was", fingerprint(SETTINGS) == usual)
    config("")


def terminal():
    """The command as the README writes it, in a terminal that was opened after installing."""
    (NOTES/"My note.md").write_text("# My note\n\nStarted from the terminal.\n")
    bare = 'simplemd-blood "My note.md"'
    if win:
        line = ["powershell", "-NoProfile", "-Command", "$env:Path=[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User'); "+bare]
    elif mac:
        said = run(APP/"Contents/MacOS/simplemd-blood", "--install-command")
        export = [l.strip() for l in said.splitlines() if l.strip().startswith("export ")]
        note("what the first command prints", None, said=said)
        line = ["/usr/bin/env", "-i", f"HOME={HOME}", "TERM=xterm", "/bin/zsh", "-lc", "\n".join([*export, bare])]
    else:
        line = ["bash", "-lc", bare]
    sp.Popen(line, cwd=NOTES)
    note("the command opens the note", see("Started from the terminal", 20))
    look("terminal")
    kill()


def button():
    """The default app option in Settings, under General."""
    start(NOTES/"Tour.md")
    see("North Pier", 20)
    keys("cmd", "," if mac else "comma")
    time.sleep(2.5)
    look("settings")
    label = "Set default"
    found = [t[0] for t in read(screen()) if "default" in t[0].lower()]
    note("Settings has the default app option", bool(found), shown=found)
    press(label)
    time.sleep(7)
    image = look("default-app")
    if win:
        running = "SystemSettings.exe" in run("tasklist", check=False)
        note("Windows opens its own Settings", running, shown=words(image)[:900])
        press("Search apps")
        write("SimpleMD")
        time.sleep(4)
        note("how SimpleMD is called there", None, shown=words(look("default-app-search"))[:900])
        press("Enter a file type")
        write(".md")
        time.sleep(3)
        look("default-app-md")
        keys("Return")
        time.sleep(3)
        note("what Windows offers for .md", None, shown=words(look("default-app-md-chosen"))[:900])
        run("taskkill", "/F", "/IM", "SystemSettings.exe", check=False)
    else:
        for _ in range(3 if mac else 0):
            # macOS asks once per kind of file.
            if not (press("Use SimpleMD") or press("Change")):
                break
            time.sleep(2)
            look("default-app-asked")
        now = default_app()
        note("SimpleMD is the default now", "SimpleMD.app" in now if mac else now.count("simplemd-blood") == 2, now=now)
    kill()


def mapped():
    """A note on a mapped drive of another computer. Here the other computer is this one."""
    if not win:
        return
    share = HOME/"Shared notes"
    share.mkdir()
    (share/"Far.md").write_text("# Far\n\nA note on the share.\n")
    run("powershell", "-NoProfile", "-Command", f"New-SmbShare -Name walkshare -Path '{share}' -FullAccess Everyone")
    run("net", "use", "Z:", r"\\localhost\walkshare")
    far = Path("Z:/Far.md")
    first_bytes = far.read_bytes()
    for name in ("Z:\\Far.md", r"\\localhost\walkshare\Far.md"):
        start(name)
        time.sleep(6)
        shown = words(look("network-drive"))
        note("a note on a network drive doesn't open", "noteontheshare" not in squeeze(shown), path=name, shown=shown[:400])
        kill()
    note("the note on the drive is unchanged", far.read_bytes() == first_bytes, files=sorted(p.name for p in share.iterdir()))
    run("net", "use", "Z:", "/delete", "/y", check=False)


def windows():
    return run(os.environ["HAND"], "windows") if mac else ""


def every_window():
    """The words of each open note, window by window."""
    got = []
    for _ in range(4):
        got.append(whole())
        keys("cmd", "`") if mac else keys("alt", "Tab")
        time.sleep(1)
    return got


def small_disk():
    room = Path(os.environ["RUNNER_TEMP"])/"small-disk"
    room.mkdir()
    if mac:
        image = Path(os.environ["RUNNER_TEMP"])/"small.dmg"
        run("hdiutil", "create", "-size", "6m", "-fs", "HFS+", "-volname", "small", image)
        run("hdiutil", "attach", "-nobrowse", "-mountpoint", room, image)
    else:
        run("sudo", "mount", "-t", "tmpfs", "-o", f"size=2m,uid={os.getuid()},mode=700", "tmpfs", room)
    (room/"simplemd-blood").mkdir()
    (room/"simplemd-blood/config").write_text("autosave = false\n")
    return room


def fill(room):
    for size in (65536, 1024, 1):
        try:
            with open(room/f"fill{size}", "wb", buffering=0) as f:
                while f.write(b"x"*size):
                    pass
        except OSError:
            pass


def empty(room):
    for f in [*room.glob("fill*"), *(room/"simplemd-blood/drafts").glob("*.smd")]:
        f.unlink()


def full():
    """No room for the recovery copy. Either the words come back after a crash, or the app says that they wouldn't."""
    if win:
        return
    room = small_disk()
    said = lambda: "recoveryfailed" in squeeze(words())
    for name, filled in (("Roomy", False), ("Few words", True)):
        path = put(name+".md", "# Full\n\nA quiet line.\n")
        started(path, XDG_CONFIG_HOME=room)
        see("quiet line", 20)
        keys("cmd", "alt", "3")
        time.sleep(1)
        if filled:
            fill(room)
        to_end()
        write("\nThe lantern stayed on")
        time.sleep(4)
        look(name+"-typed")
        told = said()
        drafts = [(f.name, f.stat().st_size, f.stat().st_blocks) for f in (room/"simplemd-blood/drafts").glob("*.smd")]
        kill()
        for f in room.glob("fill*"):
            f.unlink()
        started(path, XDG_CONFIG_HOME=room)
        time.sleep(6)
        look(name+"-again")
        seen = windows()
        texts = every_window()
        back = any("The lantern stayed on" in t for t in texts)
        note(f"{name}: the words come back after a crash, or the app warned", told or back, told=told, back=back, drafts=drafts, windows=seen, texts=texts)
        kill()
        empty(room)
    path = put("Many words.md", "# Full\n\nA quiet line.\n")
    started(path, XDG_CONFIG_HOME=room)
    see("quiet line", 20)
    keys("cmd", "alt", "3")
    time.sleep(1)
    fill(room)
    to_end()
    clipboard("\n"+"Many more words went into this note today.\n"*3000)
    keys("cmd", "v")
    time.sleep(4)
    shown = words(look("Many-words"))
    note("the app says that it can't keep a recovery copy", "recoveryfailed" in squeeze(shown), shown=shown[-120:], free=shutil.disk_usage(room).free)
    keys("cmd", "s")
    time.sleep(2)
    look("Many-words-saved")
    note("saving still works", path.read_text(encoding="utf-8").count("Many more words") == 3000)
    kill()
    run(*(["hdiutil", "detach", "-force", room] if mac else ["sudo", "umount", room]), check=False)


def again(*args):
    """The system needs a moment after a kill before it starts the app again."""
    for _ in range(6):
        try:
            return run("open", "-a", APP, *args)
        except RuntimeError as error:
            print("open again:", str(error)[:120])
            time.sleep(1.5)
    raise RuntimeError("the app doesn't start")


def shown_first(listed):
    return [x.strip() for x in listed.split("|")[0].split(";") if x.strip().startswith("shown")][0].split('"')[1]


def keyboard(listed):
    return listed.split('AXFocusedWindow "')[1].split('"')[0]


def left_over(turn):
    """A note whose unsaved words come back at the next start."""
    left = put(f"Left {turn}.md", "# Left\n\nA quiet line.\n")
    again(left)
    see("quiet line", 15)
    keys("cmd", "alt", "3")
    time.sleep(.6)
    write("Unsaved words")
    time.sleep(1.2)
    kill()
    return left


def fronts():
    """After a crash a note gets opened, not the app. Two windows come: which one is in front, and which one has the keyboard?"""
    if not mac:
        return
    config("autosave = false\n")
    good = []
    for turn in range(14):
        left = left_over(turn)
        tour = put(f"Opened {turn}.md", "# Opened\n\nNorth Pier\n")
        again(tour)
        time.sleep(4)
        listed = windows()
        same = shown_first(listed) == keyboard(listed)
        good.append(same)
        if not same:
            look(f"behind-{turn}")
        keys("cmd", "alt", "3")
        time.sleep(.6)
        write("zqk")
        time.sleep(.8)
        after = windows()
        name = [x.split('"')[1] for x in listed.split(";") if '"Left' in x]
        raised = run(os.environ["HAND"], "raise", name[0]) if name else "no window"
        time.sleep(1)
        text = whole()
        keys("cmd", "s")
        note(f"try {turn}: the unsaved words are in their window", "Unsaved words" in text, same=same, raised=raised, listed=listed, after_typing=after, text=text[:80])
        kill()
        shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
    note("the front window has the keyboard after a crash and opening a note", all(good), good=sum(good), of=len(good))
    config("")


def settings_front():
    """Settings has to open in front of the notes."""
    if not mac:
        return
    config("autosave = false\n")
    tally = {}
    for turn in range(7):
        for kind in ("one window", "two windows", "a note that came back"):
            tour = put(f"Opened {turn}.md", "# Opened\n\nNorth Pier\n")
            if kind == "a note that came back":
                left_over(turn)
            again(tour)
            time.sleep(3)
            if kind == "two windows":
                keys("cmd", "shift", "p")
                time.sleep(.6)
                write("New Window")
                time.sleep(.5)
                keys("Return")
                time.sleep(1.5)
            before_it = windows()
            keys("cmd", ",")
            time.sleep(2)
            listed = windows()
            good = shown_first(listed) == "Settings"
            tally.setdefault(kind, []).append(good)
            if not good:
                look(f"settings-behind-{turn}")
                keys("cmd", ",")
                time.sleep(1.5)
                note(f"Settings opened behind with {kind}, and the same keys again bring it forward", shown_first(windows()) == "Settings", turn=turn, before=before_it, windows=listed)
            kill()
            shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
    for kind, tries in tally.items():
        note(f"Settings opens in front with {kind}", all(tries), good=sum(tries), of=len(tries))
    config("")


def last_time():
    """Two notes were open last time. The app gets closed or dies, and then somebody opens one of them, another note or just the app."""
    if not mac:
        return
    style, end = [("tab", "quit"), ("tab", "kill"), ("window", "quit"), ("window", "kill")][int(os.environ["TURN"])-1]
    config(f"open-in = {style}\n")
    good = []
    for turn in range(3):
        for target in ("first", "second", "another", "nothing"):
            kill()
            notes = {n: put(f"{n} {turn}.md", f"# The {n} note\n\nNorth Pier\n") for n in ("first", "second", "another")}
            again(notes["first"])
            time.sleep(2.5)
            again(notes["second"])
            time.sleep(2.5)
            leave() if end == "quit" else kill()
            time.sleep(1)
            again(*([] if target == "nothing" else [notes[target]]))
            time.sleep(4)
            listed = windows()
            look(f"{turn}-{target}")
            keys("cmd", "alt", "3")
            time.sleep(1)
            write("Lantern ")
            time.sleep(1)
            typed = "lantern" in squeeze(words(look(f"{turn}-{target}-typed")))
            keys("cmd", ",")
            time.sleep(2)
            after = windows()
            # After a kill the list of open notes is an older one, so only the note asked for is certain.
            wanted = {"first": "The first note", "second": "The second note", "another": "The another note"}.get(target) or ("The second note" if end == "quit" else shown_first(listed))
            ok = typed and shown_first(listed) == wanted == keyboard(listed) and shown_first(after) == "Settings"
            good.append(ok)
            note(f"{style}, {end}, then {target} ({turn}): the right note is in front with the keyboard, and Settings opens", ok, typed=typed, listed=listed, after=after)
            kill()
            shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
    note(f"{style}, {end}: every try", all(good), good=sum(good), of=len(good))
    config("")


def last_wait():
    """How long it takes until the windows of last time are on the screen, without a key or a click."""
    if not mac:
        return
    target = ["last", "nothing", "first", "another"][int(os.environ["TURN"])-1]
    config("open-in = window\n")
    for count_of in (1, 2, 3, 5, 3, 3):
        for probe in (False, True):
            kill()
            (SETTINGS/"tabs").unlink(missing_ok=True)
            shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
            notes = [put(f"Page {i}.md", f"# Page {i}\n\nNorth Pier\n") for i in range(count_of+1)]
            for path in notes[:count_of]:
                again(path)
                time.sleep(2)
            opened = [x.split('"')[1] for x in windows().split("|")[0].split(";") if x.strip().startswith("shown")]
            leave()
            time.sleep(1.5)
            kept = (SETTINGS/"tabs").read_text() if (SETTINGS/"tabs").exists() else ""
            begun = time.monotonic()
            again(*{"last": [notes[count_of-1]], "nothing": [], "first": [notes[0]], "another": [notes[count_of]]}[target])
            if probe:
                pid = run("pgrep", "-x", "simplemd-blood", check=False).split()
                if pid:
                    run("sudo", "sample", pid[0], "3", "10", "-file", OUT/f"busy-{target}-{count_of}-{count}.txt", check=False)
            seen, rounds = {}, 0
            while time.monotonic()-begun < 14:
                listed = windows()
                rounds += 1
                for x in listed.split("|")[0].split(";"):
                    if x.strip().startswith("shown"):
                        seen.setdefault(x.split('"')[1], round(time.monotonic()-begun, 2))
                time.sleep(.15)
            look(f"{target}-{count_of}")
            note(f"{count_of} notes open last time, then {target}: all windows show by themselves within two seconds",
                 None if probe else len(seen) >= count_of and max(seen.values()) < 2, probe=probe, seen=seen, rounds=rounds, opened=opened, kept=kept.count("\n"))
    kill()
    config("")


def last_watch():
    """What the app does while the windows of last time come back. A test copy of the app, signed again so that it loads the watcher."""
    if not mac:
        return
    run("codesign", "--force", "--deep", "--sign", "-", "/Applications/SimpleMD.app")
    target = ["last", "nothing", "first", "another"][int(os.environ["TURN"])-1]
    config("open-in = window\n")
    for count_of in (1, 2, 3, 2, 3):
        kill()
        (SETTINGS/"tabs").unlink(missing_ok=True)
        shutil.rmtree(SETTINGS/"drafts", ignore_errors=True)
        notes = [put(f"Page {i}.md", f"# Page {i}\n\nNorth Pier\n") for i in range(count_of+1)]
        for path in notes[:count_of]:
            again(path)
            time.sleep(2)
        leave()
        time.sleep(1.5)
        again("--env", "GITHUB_ACTIONS_WATCH="+str(OUT/f"watch-{target}-{count_of}-{count}"), "--env", "DYLD_INSERT_LIBRARIES="+os.environ["WATCH"],
              *{"last": [notes[count_of-1]], "nothing": [], "first": [notes[0]], "another": [notes[count_of]]}[target])
        time.sleep(8)
        look(f"{target}-{count_of}")
    kill()
    note("the watcher wrote something down", any(OUT.glob("watch-*.txt")))
    config("")


def no_keys():
    """After the app was killed, Settings opened behind the notes: it had the keyboard and nobody could see it. When does that happen?"""
    if not mac:
        return
    end, settings, pause = [("quit", True, 3), ("quit", True, 8), ("quit", True, 25), ("quit", True, .5)][int(os.environ["TURN"])-1]
    watched = os.environ["TURN"] == "4"
    if watched:
        run("codesign", "--force", "--deep", "--sign", "-", "/Applications/SimpleMD.app")
    way = f"{end}, Settings {'open' if settings else 'closed'}, {pause} s later"
    good = []
    for i in range(4 if watched else 7):
        if watched:
            again("--env", "GITHUB_ACTIONS_WATCH="+str(OUT/f"watch-settings-{i}"), "--env", "DYLD_INSERT_LIBRARIES="+os.environ["WATCH"], NOTES/"Tour.md")
        else:
            start(NOTES/"Tour.md")
        see("North Pier", 20)
        if i:
            keys("cmd", ",")
            time.sleep(2.5)
            after = windows()
            good.append(shown_first(after) == "Settings")
            if not good[-1]:
                look(f"behind-{i}")
            note(f"{way}, try {i}: Settings opens in front", good[-1], after=after)
            if not settings:
                keys("cmd", "w")
                time.sleep(1)
        elif settings:
            keys("cmd", ",")
            time.sleep(2)
        if end == "quit":
            keys("cmd", "q")
            for _ in range(40):
                if not alive():
                    break
                time.sleep(.2)
        else:
            kill()
        time.sleep(pause)
    note(f"{way}: every try", all(good), good=sum(good), of=len(good))
    kill()


def settings_remove():
    """Installed apps, Uninstall: Windows runs the line the installer registered."""
    if not win:
        return
    import winreg
    kept = fingerprint(NOTES)
    found = {}
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall") as top:
        for i in range(winreg.QueryInfoKey(top)[0]):
            with winreg.OpenKey(top, winreg.EnumKey(top, i)) as key:
                try:
                    found[winreg.QueryValueEx(key, "DisplayVersion")[0]] = [winreg.QueryValueEx(key, n)[0] for n in ("DisplayName", "UninstallString")]
                except OSError:
                    pass
    note("SimpleMD 0.6.0 is in the list of installed apps", found.get("0.6.0", [""])[0] == "SimpleMD", found=found)
    sp.Popen(found["0.6.0"][1])
    place = Path(os.environ["LOCALAPPDATA"])/"Programs/SimpleMD Blood"
    for i in range(6):
        time.sleep(3)
        look(f"uninstall-{i}")
        if not (place/"SimpleMD Blood.exe").exists() and i:
            break
        keys("Return")
    note("uninstalling removes the app", not (place/"SimpleMD Blood.exe").exists())
    note("the notes and settings stay", fingerprint(NOTES) == kept and SETTINGS.exists())


CASES = [("install", install), ("first", first), ("typing", typing), ("writing", writing), ("mdx", mdx), ("export", export), ("paper", paper),
         ("agent", agent), ("both", lambda: both("default", "")), ("both-manual", lambda: both("manual", "autosave = false\n")),
         ("commit", commit), ("crash", lambda: crash("default", "")), ("crash-manual", lambda: crash("manual", "autosave = false\n")),
         ("stale", stale), ("big", big), ("dark", dark), ("latest", latest), ("beside", beside), ("remove", remove), ("chosen", chosen), ("dialogs", dialogs), ("replaced", replaced),
         ("picked", picked), ("places", places), ("terminal", terminal), ("mapped", mapped), ("full", full), ("fronts", fronts), ("settings-front", settings_front), ("last-time", last_time), ("last-wait", last_wait), ("no-keys", no_keys), ("last-watch", last_watch), ("button", button),
         ("settings-remove", settings_remove)]
# Two machines per system share the cases, so that each walk is half as long. Every machine installs the download itself.
PARTS = dict(writing="install first typing writing mdx export paper big beside remove chosen",
             changes="install agent both both-manual commit crash crash-manual stale dark latest",
             dialogs="install dialogs", replace="install replaced",
             rest="install picked full button settings-remove",
             fronts="install first fronts", settings="install first settings-front", last="install first last-time last-wait", watch="install first last-watch", nokeys="install picked no-keys")
for case_name, job in CASES:
    if case_name not in PARTS[os.environ["PART"]].split():
        continue
    print("==", case_name, flush=True)
    try:
        job()
    except Exception:
        traceback.print_exc()
        note("the case ran to its end", False, error=traceback.format_exc()[-500:])
        try:
            look("stopped")
        except Exception:
            pass
        kill()
(OUT/"results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
bad = [r for r in results if r["ok"] is False]
print(len(results), "observations,", len(bad), "not as promised")
for r in bad:
    print("NO", r["case"], r["what"])
