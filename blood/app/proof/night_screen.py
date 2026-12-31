"""Check real caret and viewport rows in both Source layouts, including reverse moves."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Chapters.md"
    raw="".join(f"Line {i:03d}\n" for i in range(180))
    note.write_bytes(raw.encode("utf-8"))
    steps=root/"steps"
    for mode in (51,84):
        profile=root/str(mode)
        profile.mkdir()
        (profile/"config").write_text("autosave=false\n")
        actions=[f"open {note}","size 820 540",f"menu {mode}","menu 167","writing-select 540 540"]
        for cmd in ("type zt","type H","type M","type L","type zz","type zb",
                    "key 102 8","key 98 8","key 100 8","key 117 8"):
            actions.extend([cmd,"mode-place"])
        steps.write_text("\n".join(actions))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
            capture_output=True,text=True,timeout=15)
        assert not run.returncode,run.stderr
        rows=[tuple(map(int,line.split()[1:3])) for line in run.stderr.splitlines() if line.startswith("mode-place ")]
        print(mode,rows)
        top,high,middle,low,center,bottom,forward,back,down,up=rows
        assert top==high==(60,60)
        height=low[1]-high[1]+1
        assert height>5 and middle==(60,60+(height-1)//2)
        assert center==(low[1]-height//2,low[1]) and bottom==low
        assert forward[1]-back[1]==height-2 and back==bottom
        assert down[1]-up[1]==height//2 and up==bottom
        assert note.read_text()==raw

    # Near the bottom the preview fits more paragraphs than Source. It must
    # not move the editor back to its own first paragraph on each keystroke.
    for count in (2,30):
        raw="Short sentence.\n\n"*count+"I kept the [packing list](Packing.md) for next year."
        for mode in (84,51,59):
            for pos in (len(raw),len(raw)//2):
                profile=root/f"{count}-{mode}-{pos}"
                note=profile.with_suffix(".md")
                note.write_bytes(raw.encode())   # Windows would write longer line ends
                profile.mkdir()
                (profile/"config").write_text("autosave=false\n")
                steps.write_text("\n".join([f"open {note}","size 860 710",f"menu {mode}",
                    f"writing-select {pos} {pos}","mode-place","key 13 0","mode-place","type z","mode-place"]))
                run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
                    SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
                    capture_output=True,text=True,timeout=15)
                assert not run.returncode,run.stderr
                before,after,typed=[tuple(map(int,line.split()[1:])) for line in run.stderr.splitlines()
                                    if line.startswith("mode-place ")]
                assert after[3]==pos+1 and typed[3]==pos+2,(mode,before,after,typed)
                assert 0<=after[0]-before[0]<=1 and typed[0]==after[0],(mode,before,after,typed)
