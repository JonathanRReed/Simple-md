"""Private PNG pasteboard, substituted file panel and the drop command in a disposable editor."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import unquote

assert os.environ["MAC_SLOT_HELD"]
build=Path(__file__).resolve().parents[2]/"build"
png=(build.parent/"spikes/page/moon.png").read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    picture=root/"moon.png"
    picture.write_bytes(png)
    huge=root/"large.png"
    with huge.open("wb") as f:
        f.write(png)
        f.truncate((25<<20)+1)
    notes=root/"notes"
    notes.mkdir()
    note=notes/"Our Note.md"
    note.write_text("Keep")
    steps=root/"steps"

    def run(name,actions,folder="assets",expected=png):
        home=root/name
        home.mkdir()
        (home/"config").write_text(f"autosave = false\nimage-folder = {folder}\n")
        steps.write_text("\n".join([f"open {note}",*actions]))
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_DRAW="cpu"),
            capture_output=True,text=True,timeout=15)
        assert not result.returncode,(name,result.stderr[-600:])
        assert note.read_text()=="Keep"
        for line in result.stderr.splitlines():
            if line.startswith("Image link ![]("):
                url=line.split("![](")[1].removesuffix(")Keep")
                assert (notes/unquote(url)).read_bytes()==expected,url

    board=f"image-board {picture}"
    run("read",[board,"menu 12","source-bytes Keep","menu 44","menu 12","source-bytes Keep"])
    run("big",["menu 51",f"image-board {huge}","menu 12","source-bytes Keep","notice-is Images must be 25 MiB or smaller."])
    assert not (notes/"assets").exists()
    undo=["carets 2,2","menu 54","source-bytes Keep"]
    with huge.open("r+b") as f:
        f.truncate(25<<20)
    run("limit",["menu 51",f"image-board {huge}","menu 12","image-link boundary/Our-Note-",*undo],
        "boundary",huge.read_bytes())
    assert [p.stat().st_size for p in (notes/"boundary").glob("Our-Note-*.png")]==[25<<20]
    run("paste",["menu 51",board,f"shot {build}/paste-before.png","menu 12","image-link assets/Our-Note-",
        f"shot {build}/paste-after.png",*undo,"menu 12","image-link assets/Our-Note-",*undo])
    assert len(list((notes/"assets").glob("Our-Note-*.png")))==2
    run("insert",["menu 51",f"image-panel {picture}","menu 73","image-link assets/Our-Note-",*undo])
    run("drop",["menu 51",f"image-drop {picture}","image-link photos/summer%20trip/Our-Note-",*undo],"photos/summer trip")
    local=notes/"photos"/"A (1).png"
    local.write_bytes(png)
    run("local",["menu 51",f"image-panel {local}","menu 73","source-bytes ![](photos/A%20%281%29.png)Keep",*undo])
    assert len(list((notes/"assets").glob("*.png")))==3
    outside=root/"outside"
    outside.mkdir()
    (notes/"escape").symlink_to(outside)
    run("blocked",["menu 51",board,"menu 12","source-bytes Keep"],"escape/hidden")
    assert not list(outside.iterdir())
    print("Private paste, size, names, undo, local links, drops and symlink refusal passed")
