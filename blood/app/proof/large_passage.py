"""A rewrite on both sides moves the only surviving passage by over half a MiB."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from drive_cases import wait_marker, finish_drive

assert os.environ["MAC_SLOT_HELD"]
def check(reopened, tmp):
    root=Path(tmp).resolve()
    note=root/"Route.md"
    marker=root/"ready.png"
    steps=root/"steps"
    original="## Ferry\n\nA quiet place to cross."
    note.write_text("Old notes.\n\n"*80+original+"\n\nOld ending."*90)
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    steps.write_text("\n".join(["reader-idle","at Ferry",*reopened,"at Ferry",f"shot {marker}","wait-for-writer",
                                "menu 4","reader-idle","at Ferry","at quiet","off-page Beginning"]))
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps,str(note)+"#ferry"],env=env,
                          stderr=subprocess.PIPE,text=True) as proc:
        wait_marker(proc,marker)
        note.write_text("Beginning.\n\n"+("The route has changed. "*30+"\n\n")*1000+original+"\n\nNew ending."*90)
        (root/".writer-done").touch()
        finish_drive(proc)
    print("Found the original passage after a large rewrite")

for mode in [[], ["menu 51","menu 187","reader-idle"]]:
    with tempfile.TemporaryDirectory() as tmp:
        check(mode,tmp)
