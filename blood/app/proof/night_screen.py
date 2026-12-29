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
