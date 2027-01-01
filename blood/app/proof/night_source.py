"""The drop cursor is separate from the permanent insertion point until drop."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from drive_cases import source

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    image=root/"Sky.png"
    image.write_bytes((Path(__file__).resolve().parents[2]/"spikes/page/moon.png").read_bytes())
    raw="A 猫 note.\r\n  End"
    note=root/"Trip.md"
    note.write_bytes(raw.encode())
    for mode in (51,84):
        profile=root/str(mode)
        profile.mkdir()
        (profile/"config").write_text("autosave=false\n")
        steps=root/"steps"
        end=len(raw.encode())
        steps.write_text("\n".join([f"open {note}",f"menu {mode}","writing-select 0 0",
            "source-at 6","drop-cursor 6","carets 0,0","drop-cursor cancel","carets 0,0",source(raw),
            "drop-cursor 6",f"image-drop {image}",source(raw.replace("猫 ","猫 ![](Sky.png)")),"menu 54",source(raw),
            f"writing-select {end} {end}","type {","key 13 0",source(raw+"{\r\n    \r\n  }"),"menu 54",source(raw+"{}"),
            "menu 54",source(raw),"writing-select 0 0","key 63235 8","carets 1,1","key 63234 10","carets 1,0",source(raw)]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),timeout=15,capture_output=True,text=True)
        assert not run.returncode,(mode,run.stderr[-400:])
        assert note.read_bytes()==raw.encode()
    # The reveal check starts in a reader, independently of either editor.
    root=Path(tmp).resolve()/"reveal"
    root.mkdir()
    profile=root/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\n")
    picture=root/image.name
    picture.write_bytes(image.read_bytes())
    image=picture
    note=root/"Picture.md"
    note.write_text("![Sky](Sky.png)")
    steps=root/"steps"
    steps.write_text("\n".join([f"open {note}","in-read",source("![Sky](Sky.png)"),"reader-idle","inside-image","memory-picture-menu",f"image-menu {image}","menu 201",f"clipboard-is reveal {image}"]))
    run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),timeout=15,capture_output=True,text=True)
    assert not run.returncode,run.stderr[-400:]
    # Drops land in the bottom 24pt strip when clear, but never behind an active status bar.
    tall=root/"Tall.md"
    tall.write_bytes("".join(f"Line {i:04d} text.\n" for i in range(400)).encode())
    for vim,expect_ok in [(False,True),(True,False)]:
        p2=root/f"strip-{vim}"
        p2.mkdir()
        (p2/"config").write_text("autosave=false\n")
        steps.write_text("\n".join([f"open {tall}","size 800 500","menu 51"]+(["menu 167"] if vim else [])+["to 20 490","drop-cursor 256"]))
        r2=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(p2),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),timeout=15,capture_output=True,text=True)
        assert (r2.returncode==0)==expect_ok,(vim,r2.stderr[-200:])
    print("Drop, cancel, pair indentation, Control arrows and exact undo passed")
