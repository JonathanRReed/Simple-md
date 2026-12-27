"""Exercise Folder Files and Open Quickly against disposable directory trees."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    steps=root/"steps"
    files=root/"notes"
    files.mkdir()
    home=root/"home"
    home.mkdir()
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")

    def run(note,*actions,config=""):
        (home/"config").write_text(config)
        (home/"state").unlink(missing_ok=True)
        steps.write_text("\n".join([f"open {files/note}",*actions]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,text=True,capture_output=True,timeout=16)
        assert run.returncode==0,(note,actions[:3],run.stderr[-400:])

    for name in ["Note2.md","Note10.MDX","Note3.txt","Note8.markdown",".hidden.md","Note6.jpg","Note7.mdown","Note9.mkd"]:
        (files/name).write_text(name)
    (files/"Note5.md").symlink_to(files/"Note2.md")
    choices="choices Note2.md|Note5.md|Note7.mdown|Note8.markdown|Note9.mkd|Note10.MDX"
    run("Note2.md","at Note2","menu 37",choices,"type Note8","choices Note8.markdown","key 13 0",
        "source-bytes Note8.markdown","menu 37","menu 30","source-bytes Note2.md","menu 194","choices Note2.md")
    run("Note2.md","menu 37","picker-row Note2.md","click","choices","pane-id 1","source-bytes Note2.md")
    run("Note2.md","menu 182","source-bytes Note10.MDX","menu 181","source-bytes Note2.md")
    run("Note3.txt","menu 182","source-bytes Note2.md","menu 30","menu 181","source-bytes Note2.md")
    run("Note2.md","menu 39","menu 37","type Note9","key 13 0","source-bytes Note9.mkd","menu 194","choices Note2.md|Note9.mkd")
    run("Note2.md","menu 37","choices","menu 36","type Files in This Folder","choices",config="folder-files = false\n")
    run("Note2.md","menu 35","type n8mrk","choices Note8.markdown","key 13 0","source-bytes Note8.markdown",
        "menu 35","type Note2","key 13 0","source-bytes Note2.md","menu 194","choices Note2.md|Note8.markdown",config="open-in = window\n")
    run("Note2.md","menu 35","type Note7","key 13 1","at Note2","at-right Note7")
    run("Note2.md","menu 36","type Note9","choices Note9.mkd","key 13 0","source-bytes Note9.mkd")
    for click in ["command-click","control-click","middle-click"]:
        run("Note2.md","menu 37","picker-row Note9.mkd",click,"source-bytes Note9.mkd","menu 194","choices Note2.md|Note9.mkd")
    query="🏔"*127+"é"
    run("Note2.md","menu 35","type "+query+"🏔xy","picker-query "+query+"x","choices","picker-label No matching files",
        "key 27 0","menu 36","type qqqqqqq","choices","picker-label No matching commands or files")
    print("Folder order, pins, navigation, palette and split passed",flush=True)
    for folder in [".private","node_modules","Package.app","123456","a/b/c/d/e/f","a/b/c/d/e/f/g"]:
        path=files/folder
        path.mkdir(parents=True)
        (path/"Target.md").write_text(folder)
    (files/"123456"/"River.md").touch()
    (files/"Riverbed.md").touch()
    (files/"123456"/"Stone.md").touch()
    (files/"Stone.md").touch()
    (files/"Mirror").symlink_to(files/"123456")
    (files/"TargetAlias.md").symlink_to(files/"Note2.md")
    run("Note2.md","menu 35","type Target","choices Target.md|Target.md","hints 123456|f","key 27 0",
        "menu 35","type River","choices River.md|Riverbed.md")
    for i in range(1,402): (files/f"Trail {i}.md").write_text(str(i))
    run("Trail 201.md","menu 37","choices "+"|".join(f"Trail {i}.md" for i in range(51,351)))
    run("Trail 401.md","menu 37","choices "+"|".join(f"Trail {i}.md" for i in range(102,402)))
    run("Note2.md","menu 35","type Trail","choices "+"|".join(f"Trail {i}.md" for i in range(1,201)))
    print("Fallback depth, excluded trees and both result limits passed")
