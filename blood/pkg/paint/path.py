"""Prove renderer selection on the instrumented app. Run inside mac-slot."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    note=root/"page.md"
    note.write_text("# The night sky\n\nThe moon is up. 🌙\n")
    for mode in ("metal","cpu","default"):
        profile=root/mode
        png=root/f"{mode}.png"
        steps=root/"steps"
        steps.write_text(f"open {note}\nreader-idle\nat moon\nshot {png}\nmark 200")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
        if mode=="default": env.pop("SIMPLEMD_BLOOD_DRAW",None)
        else: env["SIMPLEMD_BLOOD_DRAW"]=mode
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=8)
        assert p.returncode==0,p.stderr
        print(mode,p.stderr.strip(),flush=True)
        assert ("metal device" in p.stderr)==(mode=="metal"),mode
        if mode=="metal": assert "color blit" not in p.stderr,p.stderr
        if mode=="default": assert png.read_bytes()==(root/"cpu.png").read_bytes()
