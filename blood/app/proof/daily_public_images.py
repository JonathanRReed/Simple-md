"""Test the detected Astro public directory across paste, insert, display and export."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import unquote

assert os.environ["MAC_SLOT_HELD"]
binary=sys.argv[1]
build_root=Path(__file__).resolve().parents[2]
png=(build_root/"spikes/page/moon.png").read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    site=root/"site"
    notes=site/"src/content/blog"
    notes.mkdir(parents=True)
    note=notes/"Sea.md"
    note.write_text("Keep")
    marker=site/"astro.config.mjs"
    marker.write_text("throw new Error('must never run')")
    public=site/"public"
    board=root/"outside.png"
    board.write_bytes(png)
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
    steps=root/"steps"
    def run(actions):
        steps.write_text("\n".join([f"open {note}",*actions]))
        r=subprocess.run([binary,"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=12)
        assert not r.returncode,r.stderr[-400:]
        return r.stderr

    for folder,link in [("public","/"),("public/photos","/photos/")]:
        (home/"config").write_text("autosave = false\nimage-folder = "+folder)
        log=run(["menu 51",f"image-board {board}","menu 12",f"image-link {link}Sea-","menu 54","source-bytes Keep"])
        url=log.split("Image link ![](")[1].split(")Keep")[0]
        file=public/unquote(url[1:])
        assert file.read_bytes()==png and not (notes/"public").exists()
        run(["menu 51",f"image-panel {file}","menu 73",f"source-bytes ![]({url})Keep","menu 54","source-bytes Keep"])
    other=site/"art"/"Sea (1).png"
    other.parent.mkdir()
    other.write_bytes(png)
    run(["menu 51",f"image-panel {other}","menu 73","source-bytes ![](../../../art/Sea%20%281%29.png)Keep","menu 54"])
    external=root/"external"
    external.mkdir()
    (external/"cloud.png").write_bytes(png)
    (public/"alias").symlink_to(external)
    copies=set((public/"photos").iterdir())
    run(["menu 51",f"image-panel {public}/alias/cloud.png","menu 73","image-link /photos/Sea-","menu 54"])
    assert len(set((public/"photos").iterdir())-copies)==1
    assert (external/"cloud.png").read_bytes()==png
    (public/"moon.png").write_bytes(png)
    note=notes/"Display.md"
    note.write_text("![Moon](/moon.png)")
    run(["source-bytes ![Moon](/moon.png)", "reader-idle","menu 49","picture moon.png","key 27 0","web-output loaded"])
    note.write_text('<picture><source srcset="/moon.png 1x, /moon.png 2x"><img alt="Moon" src="/missing.png"></picture>')
    run(["web-output loaded"])
    responsive=note.read_text()
    (public/"wave.svg").write_bytes((build_root/"spikes/page/wave.svg").read_bytes())
    note.write_text("![Wave](/wave.svg)")
    run(["web-output loaded"])
    note.write_text(responsive)
    marker.unlink()
    run(["web-output missing"])
    marker.touch()
    public.rename(root/"elsewhere")
    public.symlink_to(root/"elsewhere")
    run(["web-output missing"])
    note=notes/"Project.md"
    marker.unlink()
    note.write_text("![Moon](../../../art/Sea%20%281%29.png)")
    run(["web-output missing"])
    (site/".git").mkdir()
    run(["web-output loaded"])
    note.write_text("![Moon](../../../../outside.png)")
    run(["web-output missing"])
    marker.touch()
    note=notes/"Blocked.md"
    note.write_text("Keep")
    before=set((root/"elsewhere").rglob("*"))
    run(["menu 51",f"image-board {board}","menu 12","source-bytes Keep"])
    assert set((root/"elsewhere").rglob("*"))==before
    print("Astro public roots, nested links, responsive HTML/PDF and symlink refusal passed")
