"""Check exact source bytes around local image and HTML insertions, then undo."""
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
    profile=root/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\n")
    env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile),
             SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    image=root/"Quiet moon.png"
    image.write_bytes((Path(__file__).resolve().parents[2]/"spikes/page/moon.png").read_bytes())
    for index,ending in enumerate(("\n","\r\n","\r")):
        for j,tail in enumerate(("",ending)):
            note=root/f"Trip {index}-{j}.md"
            raw=ending.join(["North","South","East","West"])+tail
            note.write_bytes(raw.encode())
            steps=root/"steps"
            actions=[f"open {note}","insert-filter png jpg jpeg gif webp svg avif"]
            for mode in (51,59,84):
                for at in [len("North"+ending),len(raw)-len(tail)]:
                    actions += [f"menu {mode}",f"writing-select {at} {at}",f"image-panel {image}","menu 73",
                        source(raw[:at]+"![](Quiet%20moon.png)"+raw[at:]),"menu 54",source(raw),
                        f"writing-select {at} {at}","private-html <p>One</p><p>Two</p>","menu 72",
                        source(raw[:at]+"One"+ending*2+"Two"+raw[at:]),"menu 54",source(raw)]
            steps.write_text("\n".join(actions))
            run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=25,
                               capture_output=True,text=True)
            assert not run.returncode,(index,j,run.stderr[-500:])
            assert note.read_bytes()==raw.encode()
    print("Local images and HTML preserved CR, LF, CRLF and both final newline states in all writing modes")
