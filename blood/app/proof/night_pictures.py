"""Take the same 2x frames in two builds. No windows or personal files."""
import os
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
out=Path(__file__).resolve().parents[2]/"build"/"pictures"
out.mkdir(exist_ok=True, parents=True)
assert len(sys.argv)==3
for side,binary in zip(("before","after"),sys.argv[1:]):
    for theme in ("light","dark"):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            notes=[root/"Harbor"/name for name in ("Harbor.md","Coast.md","Walk.md","Ferry.md","Routes.md","Dates.md")]
            notes[0].parent.mkdir()
            for note in notes:
                note.write_text("North shore\nSouth ferry\nGreat lakes\n\nTake the last boat.")
            notes[-1].write_text("".join(f"## Landing {i}\n\n"+"Walk to the water.\n\n"*5 for i in range(30)))
            state="window = 0 0 720 554\n"+"".join(f"recent = 0 0 {file}\n" for file in notes)
            env=dict(os.environ,SIMPLEMD_BLOOD_DRAW="cpu")
            base=[f"open {notes[0]}","menu 51","menu 167","writing-select 0 0"]
            for name,commands in {
                "quick":[f"open {notes[0]}","menu 35"],
                "rail":[f"open {notes[-1]}","reader-idle","rail-view start"],
                "accent":[f"open {notes[0]}","menu 51","writing-select 0 11"],
                "fallback":[f"open {notes[0]}"],
                "welcome":[],
                "copied":[f"open {notes[0]}","menu 11"],
                "failed":[f"open {notes[0]}","menu 51","writing-select 0 5","deny-copy","menu 57"],
                "offer":["handler 10 other"] if side=="after" else [],
                "pending":["handler 10 other","offer set","click"] if side=="after" else [],
                "block":base+["key 118 8","type jj3l"],
                "command":base+["type :%s/shore/pier/g"],
                "vim-find":base+["type /or","key 13 0"],
                "macro":base+["type qa"],
                "drop":[f"open {notes[0]}","menu 51","writing-select 0 0","source-at 7"]+(["drop-cursor 7"] if side=="after" else []),
                "brackets":[f"open {notes[0]}","menu 51","writing-select 11 11","type ("],
                "palette":[f"open {notes[0]}","menu 36","type New"],
                "tab-drag":[f"open {notes[0]}",f"open {notes[1]}","menu 194"]+(["grab-tab 1","over-tab 0 before"] if side=="after" else []),
                "sidebar":[f"open {notes[0]}","menu 194"],
                "missing-shape":[f"open {notes[0]}","menu 84"]+(["missing-shape on"] if side=="after" else []),
                "readers":[f"open {notes[0]}",f"open {notes[1]}","menu 92"],
                "stacked":[f"open {notes[0]}",f"open {notes[1]}","menu 193"],
                "split":[f"open {notes[0]}","menu 84"],
            }.items():
                # The driver stores its edit state under the allowed root.
                # Each picture needs both a new root and a new profile.
                case=root/name/"session-proof"
                case.mkdir(parents=True)
                shutil.copytree(notes[0].parent,case/"Harbor")
                profile=case/"profile"
                profile.mkdir()
                env.update(HOME=str(case),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(case))
                (profile/"config").write_text(f"appearance={theme}\nautosave=false\n")
                commands=[command.replace(str(root/"Harbor"),str(case/"Harbor")) for command in commands]
                if name=="fallback":
                    (profile/"config").write_text(f'appearance={theme}\nautosave=false\nreading-font-family="Missing Ferry Font"\n')
                (profile/"state").write_text(state.replace(str(root/"Harbor"),str(case/"Harbor")))
                path=out/f"{name}-{theme}-{side}.png"
                steps=case/"steps"
                steps.write_text("\n".join(["size 720 554",*commands,"reader-idle",f"shot {path}"]))
                run=subprocess.run([binary,"--headless-drive",steps],env=env,capture_output=True,timeout=12)
                assert not run.returncode,(path,run.stderr[-500:])
                assert Image.open(path).size==(1440,1108),(path,Image.open(path).size)
print("Matched 2x pictures in",out)
