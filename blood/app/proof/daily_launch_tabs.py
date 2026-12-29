"""Launch a file beside inactive pins. A duplicate path must keep the original edit."""
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from fixtures import desk_path, unreadable
import time

assert os.environ["MAC_SLOT_HELD"]
build=Path(__file__).resolve().parents[2]/"build"
with tempfile.TemporaryDirectory() as tmp, ExitStack() as files:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    paths=[root/(name+".md") for name in ("North","West","East","South")]
    for file in paths: file.write_text(file.stem)
    link=root/"Other.md"
    link.symlink_to(paths[0])
    unavailable=root/"Unavailable.md"
    unavailable.touch()
    files.enter_context(unreadable(unavailable))
    steps=root/"steps"

    def check(state,actions,launch=True):
        (home/"config").write_text("autosave = false\ntab-style = top\n")
        (home/"state").write_text(state)
        steps.write_text("\n".join(actions))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps,*([paths[0]] if launch else [])],env=dict(os.environ,
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_DRAW="cpu"),
            timeout=15,capture_output=True,text=True)
        assert run.returncode==0,(run.stderr[-600:],actions)
        assert all(file.read_text()==file.stem for file in paths)

    changed=[f"open {paths[1]}","menu 194","menu 51","writing-select 0 0","type x"]
    if "--before" in sys.argv:
        check("",[*changed,f"shot {build}/edited-before.png","menu 54"])
        sys.exit()
    state="".join(f"pin = {p}\n" for p in [paths[2],unavailable,root/"gone.md",paths[1],paths[2],paths[3]])
    check(state,["source-bytes South","sleeping-pins East.md|West.md","menu 194","choices East.md|West.md|South.md"],False)
    check("",[f"open {paths[1]}",f"open {paths[2]}","menu 194","menu 189","key 63232 0","key 127 0",
        "choices North.md|East.md","source-bytes East"])
    (home/"config").write_text("autosave = false\ntab-style = top\n")
    check("",[*changed,"hints "+root.name+"|Edited","selected-control West.md, Edited",f"shot {build}/edited-after.png",
        "menu 54","hints "+root.name+"|"+root.name,"selected-control West.md"])
    check(state,["source-bytes North","sleeping-pins East.md|West.md|South.md",
        "menu 194","choices East.md|West.md|South.md|North.md","hints Pinned|Pinned|Pinned|"+root.name,
        "menu 194","source-bytes North","menu 109","source-bytes West","sleeping-pins East.md|South.md",
        "menu 108","source-bytes East","menu 110","source-bytes South","sleeping-pins","menu 111","source-bytes North"])
    check("",["menu 51","type Hello",f"open {paths[1]}",f"open {link}","source-bytes HelloNorth",
        "menu 194","choices North.md|West.md","hints Edited|"+root.name,"menu 194","menu 54","source-bytes North"])
    check("",[f"open {paths[1]}","menu 51","writing-select 2 2","menu 101","source-bytes North",
        "menu 38","source-bytes West","in-read"])
    check("",[f"open {paths[2]}","menu 39",f"open {paths[1]}","menu 39","menu 7","quit?"])
    saved=(home/"state").read_text()
    assert [line for line in saved.splitlines() if line.startswith("pin = ")]==[f"pin = {desk_path(paths[2])}",f"pin = {desk_path(paths[1])}"]
    check(saved,["source-bytes North","sleeping-pins East.md|West.md","menu 194","choices East.md|West.md|North.md"])
    (home/"state").write_text(state)
    barrier=root/"ready.png"
    failed=root/"failed.png"
    steps.write_text("\n".join(["sleeping-pins East.md|West.md|South.md",f"shot {barrier}","reader-idle","menu 108",
        "retry-pin",f"shot {failed}","reader-idle","click","source-bytes East"]))
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps,paths[0]],env=dict(os.environ,
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_DRAW="cpu"),stderr=subprocess.PIPE) as p:
        for marker in (barrier,failed):
            until=time.monotonic()+8
            while not marker.exists():
                assert p.poll() is None,p.stderr.read()
                assert time.monotonic()<until
                time.sleep(.005)
            if marker==barrier: paths[2].unlink()
            else: paths[2].write_text("East")
        assert p.wait(timeout=6)==0,p.stderr.read()
    (build/"retry-pin.png").write_bytes(failed.read_bytes())
    print("Empty launch, sidebar deletion and retry after pin removal passed")
    print("Stored pin order, lazy reads, launch focus, alias identity and path-only reopen passed")
