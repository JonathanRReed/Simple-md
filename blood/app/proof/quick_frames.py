"""Compare the first Open Quickly results and the words painted in each row."""
from pathlib import Path
from PIL import Image, ImageChops
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"session-proof"
    repo = root/"Project"
    repo.mkdir(parents=True)
    (repo/"package.json").write_text("{}")
    start = repo/"Start.md"
    start.write_text("Home")
    other = repo/"Other.md"
    other.write_text("Other")
    outside = root/"Outside.md"
    outside.write_text("Elsewhere")
    for group in ("East", "West"):
        folder = repo/"Trips"/group
        folder.mkdir(parents=True)
        (folder/"West pier.md").write_text(group)

    def run(name, actions):
        home = root/name
        home.mkdir()
        (home/"config").write_text("autosave=false\nui-motion=off\nappearance=light\n")
        (home/"state").write_text("window = 0 0 860 500\n")
        env = dict(os.environ, HOME=str(root), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                   SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_DRAW="cpu")
        steps = root/"steps"
        steps.write_text("\n".join(actions))
        result = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env,
                                capture_output=True, text=True, timeout=18)
        assert not result.returncode, (name, result.stderr[-500:])

    def shot(name):
        return f"shot {root}/{name}.png"

    def row(name, index=0, folder=False):
        image = Image.open(root/f"{name}.png").convert("RGB")
        assert image.size == (1720, 1000)
        # A 568-point picker starts at x=146. Results follow its 56-point header.
        y = 2*(67+56+32*index)
        x,right = (1120,1392) if folder else (376,625)
        return image.crop((x,y,right,y+64))

    # Exclude recents. The result is outside the current project's search tree.
    run("open", [f"open {other}", f"open {outside}", f"open {start}", "menu 6", "first-picker 35 Outside.md",
        "choices Other.md|Outside.md|Start.md", shot("unfiltered"),
        f"first-shot {root}/first.png type Outside", "choices Outside.md",
        shot("settled"), "key 13 0", "source-bytes Elsewhere"])
    assert row("unfiltered").tobytes()!=row("first").tobytes()
    assert row("first").tobytes()==row("settled").tobytes()
    assert len(row("first").getcolors(100000))>10, "no text on first frame"

    actions = [f"open {start}"]
    for query in ("Trips", "West", "pier", "West pier", "East", "East pier"):
        name = query.replace(" ", "-")
        actions.extend(["menu 35", "type "+query])
        if query.startswith("East"):
            actions.extend(["choices West pier.md", "hints Trips/East", shot(name)])
        else:
            actions.extend(["choices West pier.md|West pier.md", "hints Trips/East|Trips/West",
                            shot(name), "key 63233 0", shot(name+"-down")])
        actions.append("key 27 0")
    run("words", actions)
    # Sample clear of the letters. The selection must follow Down.
    def fills(q):
        return [row(q,i).getpixel((230,32)) for i in (0,1)]
    assert fills("West")[0]!=fills("West")[1]
    assert fills("West")==fills("West-down")[::-1]
    for suffix in ("", "-down"):
        for i in (0,1):
            def title(q):
                return row(q+suffix,i)
            # The first word stays plain for "pier". Adding West changes it.
            first = (0,0,55,64)
            assert title("Trips").crop(first).tobytes()==title("pier").crop(first).tobytes()
            assert title("West").crop(first).tobytes()==title("West-pier").crop(first).tobytes()
            assert ImageChops.difference(title("West"),title("Trips")).crop(first).getbbox()
            assert ImageChops.difference(title("pier"),title("Trips")).crop((76,0,121,64)).getbbox()
            # West occurs in both the filename and the second folder.
            assert row("West"+suffix,i,True).tobytes()==row("pier"+suffix,i,True).tobytes()
    assert row("East-pier").tobytes()==row("pier").tobytes()
    assert row("East-pier",folder=True).tobytes()==row("East",folder=True).tobytes()
    assert row("East",folder=True).tobytes()!=row("pier",folder=True).tobytes()
    print("Open tabs on first submission, keyboard highlights and folder matches passed")
