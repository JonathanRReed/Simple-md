"""Relative images need a note folder, even when the working directory has the file."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
binary=Path(sys.argv[1]).resolve()
source=Path(__file__).resolve().parents[2]/"spikes/page/moon.png"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    raw="![Moon](moon.png)"
    for name in ["pipe","untitled","saved","formats"]:
        folder=root/name
        folder.mkdir()
        home=folder/"profile"
        home.mkdir()
        (home/"config").write_text("autosave = false\n")
        image=folder/"moon.png"
        image.write_bytes(source.read_bytes())
        note=folder/"Test.md"
        note.write_text(raw)
        args=[note]
        actions=[]
        if name=="pipe":
            args=["-"]
            actions=["in-read","no-image","web-output missing"]
        elif name=="untitled":
            actions=["menu 3","menu 73","notice-is Save the document before inserting an image.",
                f"image-board {image}","menu 12","notice-is Save the document before inserting an image.",
                "source-bytes","menu 59","private-paste "+raw,"menu 162","writing-select 0 0",
                "source-bytes "+raw,"no-image","web-output missing"]
        elif name=="formats":
            actions=["menu 51","writing-select 0 0"]
            for ext in ["png","jpg","jpeg","gif","webp","svg","avif","heic","tiff","txt","md","pdf"]:
                path=folder/("choose."+ext)
                path.write_bytes(image.read_bytes())
                actions.extend([f"image-panel {path}","menu 73"])
                if ext not in {"txt","md","pdf"}:
                    actions.extend([f"source-bytes ![](choose.{ext})"+raw,"carets 2,2","menu 54"])
                actions.append("source-bytes "+raw)
        else:
            actions=["reader-idle","menu 49","picture moon.png","key 27 0","web-output loaded"]
        steps=folder/"steps"
        steps.write_text("\n".join(actions))
        run=subprocess.run([binary,"--headless-drive",steps,*args],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(folder),SIMPLEMD_BLOOD_DRAW="cpu"),cwd=folder,input=raw.encode(),capture_output=True,timeout=12)
        assert not run.returncode,(name,run.stderr[-500:])
        assert note.read_text()==raw and not (folder/"assets").exists()
    print("Untitled, stdin, saved control, insertion gate and file type filter passed")
