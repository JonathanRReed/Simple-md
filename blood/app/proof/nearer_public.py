"""Change the generated project root after the image has been read, without changing the note."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"session-proof"
    project=home/"Site"
    nested=project/"Docs"
    folder=nested/"Notes"
    folder.mkdir(parents=True)
    (project/"astro.config.mjs").touch()
    (project/"public").mkdir()
    Image.new("RGB",(120,80),"green").save(project/"public"/"Pier.png")
    note=folder/"Route.md"
    body="![Pier](/Pier.png)\n\nHarbor"
    note.write_text(body)
    steps=home/"steps"
    ready=home/"ready.png"
    steps.write_text("\n".join([f"open {note}","reader-idle","menu 49","picture Pier.png","key 27 0",
        "web-output loaded",f"shot {ready}","wait-for-writer","menu 25","reader-idle","no-image","web-output missing","at Harbor"]))
    (home/"profile").mkdir()
    (home/"profile/config").write_text("appearance=light\n")
    env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as p:
        deadline=time.monotonic()+8
        while not ready.exists():
            assert p.poll() is None,p.stderr.read()
            assert time.monotonic()<deadline
            time.sleep(.01)
        (nested/"public").mkdir()
        (nested/"astro.config.mjs").touch()
        (home/".writer-done").write_text("ok")
        _,error=p.communicate(timeout=12)
        assert not p.returncode,error[-600:]
    assert note.read_text()==body
    print("The next layout, HTML and PDF no longer use the outer public picture.")
