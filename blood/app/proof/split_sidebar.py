"""Keep the tab list independent of either split reader, even after relaunch."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"Voyage"
    root.mkdir()
    a,b=root/"Journal.md",root/"Crossing.md"
    a.write_text("# Journal\n\nThe ferry leaves at **eight**.\n\n## On the water\n\nKeep the island on your left.")
    b.write_text("# Crossing\n\nFollow the path down to the pier.\n\n## Return trip\n\nThe last boat leaves before sunset.")
    steps=root/"steps"
    for tag,first,second,axis in [(92,"Left","Right","ratio"),(193,"Top","Bottom","stack")]:
        home=root/axis
        home.mkdir()
        (home/"config").write_text("ui-motion=off\nfolder-files=false\n")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                 SIMPLEMD_BLOOD_RESTORE="1",SIMPLEMD_BLOOD_DRAW="cpu")
        def run(*actions):
            steps.write_text("\n".join(actions))
            result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=20,capture_output=True,text=True)
            assert not result.returncode,(axis,result.stderr[-600:])
        start=[f"open {a}",f"open {b}","size 1100 650"]
        if "SPLIT_PICTURES" in os.environ:
            out=Path(os.environ["SPLIT_PICTURES"]).resolve()
            out.mkdir(exist_ok=True,parents=True)
            (home/"state").write_text("window = 0 0 1100 650\n")
            run(*start,f"shot {out}/{axis}-single.png",f"menu {tag}",f"shot {out}/{axis}-top.png",
                f"menu {tag}","menu 194",f"shot {out}/{axis}-list.png",f"menu {tag}",
                "reader-idle",f"shot {out}/{axis}-both.png")
            (home/"config").write_text("ui-motion=off\nfolder-files=false\ntab-style=sidebar\n")
            (home/"state").write_text("window = 0 0 420 400\n")
            run(*start[:2],f"menu {tag}","reader-idle",f"shot {out}/{axis}-small.png")
            continue
        run(*start,"menu 194",f"menu {tag}","sidebar 180",f"{axis} 50","at Crossing","at-right Journal",
            f"sidebar-pane Crossing.md, {first} pane", "picker-row Journal.md","click","focused-reader "+str(a),
            f"sidebar-pane Journal.md, {second} pane","at Crossing","click","focused-reader "+str(b),
            "at-right Journal","click","focused-reader "+str(a),"menu 194","sidebar 0",f"{axis} 50",
            "menu 194","sidebar 180","resize-tabs 255","sidebar 255","menu 189","key 9 0",
            "key 63235 2","sidebar 265",f"{axis} 50",f"move-{'split' if tag==92 else 'stack'} 60",f"{axis} 60",
            "size 420 400","sidebar 184",f"{axis} 60","size 1100 650","sidebar 265",
            "menu 94","zen 1","sidebar 0","key 27 0","zen 0","sidebar 265",f"{axis} 60",
            "grab-tab 0","over-tab 1 after","release-tab 1 after","choices Crossing.md|Journal.md",
            "focused-reader "+str(a),f"sidebar-pane Journal.md, {second} pane","menu 7","quit?")
        run("size 1100 650","reader-idle","sidebar 265",f"{axis} 60","focused-reader "+str(a),
            f"sidebar-pane Journal.md, {second} pane","menu 101","split closed","sidebar 265","at Crossing",
            "choices Crossing.md","selected-control Headings")
        spare=root/"Harbor.md"
        spare.write_text("# Harbor")
        (home/"tabs").unlink()
        run("size 1100 650",f"open {b}",f"open {a}",f"open {spare}","sidebar 265",f"menu {tag}",
            "choices Crossing.md|Journal.md|Harbor.md","picker-row Crossing.md","click","at Crossing","at-right Journal",
            f"sidebar-pane Crossing.md, {first} pane","picker-row Journal.md","click","picker-row Harbor.md","click",
            "at Crossing","at-right Harbor",f"sidebar-pane Harbor.md, {second} pane")
        print(first,second,"sidebar, focus, resize, drag, Zen, relaunch and close passed")
