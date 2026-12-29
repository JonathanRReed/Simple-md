"""Search a project with the same file name in two subfolders."""
from pathlib import Path
import os,sys,tempfile,subprocess

assert os.environ["MAC_SLOT_HELD"]
build=Path(__file__).resolve().parents[2]/"build"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/".home"
    home.mkdir()
    (root/"package.json").write_text("{}")
    note=root/"Start.md"
    note.write_text("# Project")
    for group in ("East","West"):
        path=root/"Trips"/group
        path.mkdir(parents=True)
        (path/"West pier.md").write_text(group)
    actions=[f"open {note}","menu 35","type West pier","choices West pier.md|West pier.md"]
    if "--before" in sys.argv:
        actions.append(f"shot {build}/paths-before.png")
    else:
        actions+=["hints Trips/East|Trips/West".replace("/",os.sep),f"shot {build}/paths-after.png","key 63233 0",
                  f"shot {build}/paths-next.png","key 13 0","source-bytes West","menu 35","type East pier","choices West pier.md",
                  "hints Trips/East".replace("/",os.sep),f"shot {build}/paths-filter.png","key 13 0","source-bytes East"]
    steps=root/"steps"
    steps.write_text("\n".join(actions))
    result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_DRAW="cpu"),
        capture_output=True,text=True,timeout=10)
    assert not result.returncode,result.stderr[-300:]
print("Project query and keyboard selection passed")
