"""Follow the footer action and copy a different heading without navigating."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp).resolve()
    note=root/"Trip.md"
    raw="# Ferry\n\n"+"Coast.\n\n"*30+"## South pier\n\nReturn."
    note.write_text(raw)
    out=Path(os.environ.get("BUTTON_PICTURES",root))
    for theme in ("light","dark"):
        home=root/theme
        home.mkdir()
        (home/"config").write_text(f"appearance={theme}\nshow-document-info=true\nui-motion=off\n")
        steps=root/"steps"
        actions=[f"open {note}","size 900 640",f"shot {out}/footer-{theme}.png"]
        if "--before" in sys.argv:
            actions+=["to 22 622","click","outline-is 0","menu 34"]
        else:
            actions+=["to 22 622","click","outline-is 1"]
        actions+=["to 220 128",f"shot {out}/link-{theme}.png","private-paste unchanged","click"]
        if "--before" in sys.argv:
            actions+=["clipboard-is unchanged"]
        else:
            actions+=["clipboard-is #south-pier","notice-is Heading link copied.","at Ferry","off-page Return"]
        steps.write_text("\n".join(actions))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
            timeout=12,capture_output=True,text=True)
        assert not run.returncode,run.stderr[-500:]
        assert note.read_text()==raw
