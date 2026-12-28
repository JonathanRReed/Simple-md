"""Compare actual rail focus and hover labels in a document with frontmatter."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
out=Path("build/pictures").resolve()
out.mkdir(exist_ok=True,parents=True)
gap="Water.\n\n"*65
body="---\ntitle: Coast\n---\n\n# North\n\n"+gap+"## East\n\n"+gap+"### South\n\n"+gap
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note=root/"Trip.md"
    note.write_text(body)
    steps=root/"steps"
    def run(key,actions,binary=sys.argv[1],theme="light"):
        profile=root/key
        profile.mkdir()
        (profile/"config").write_text(f"appearance={theme}\nui-motion=off\nautosave=false\n")
        (profile/"state").write_text("window = 0 0 700 500\n")
        steps.write_text("\n".join([f"open {note}","reader-idle",*actions]))
        p=subprocess.run([binary,"--headless-drive",steps],capture_output=True,text=True,timeout=14,env=dict(
            os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"))
        assert not p.returncode,(key,p.stderr[-600:])
        assert note.read_text()==body
    run("keys",["key 63241 0","hover-is H1 · North","key 63233 0","hover-is H2 · East","to 300 220",
         "hover-is H2 · East","key 63275 0","hover-is H3 · South","key 63232 0","hover-is H2 · East",
         "key 13 0","at East","off-page North","key 63273 0","hover-is H1 · North","key 32 0","at North",
         "key 27 0","hover-is","rail-at 2","hover-is H3 · South","to 300 250","hover-is"])
    run("threshold",["rail-threshold","progress 21 29","rail-drag 75 75","progress 73 78"])
    run("back",["rail-at 1","click","at East","off-page North","rail-at 2","click","at South",
         "menu 30","at East","off-page North","off-page South","menu 31","at South"])
    for theme in ("light","dark"):
        for name,exe in [("before",sys.argv[2]),("after",sys.argv[1])]:
            key=f"rail-{theme}-{name}"
            shot=out/(key+".png")
            run(key,["key 63241 0","key 63233 0",f"shot {shot}"],exe,theme)
            assert Image.open(shot).size==(1400,1000)
print("Rail focus, nonzero Back, click and scrub threshold passed.")
