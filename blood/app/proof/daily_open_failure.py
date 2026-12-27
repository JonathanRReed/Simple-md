"""Exercise failed opens on disposable paths with and without a recent entry."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
build=Path(__file__).resolve().parents[2]/"build"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"home"
    home.mkdir()
    first=root/"Start.md"
    first.write_text("North")
    missing=root/"Moved.md"
    binary=root/"Binary.md"
    binary.write_bytes(b"\x00\x01\x02")
    state=home/"state"
    state.write_text(f"recent = 0 0 {missing}\n")
    steps=root/"steps"
    before="--before" in sys.argv
    for note,button in [(missing,"Remove from Recents"),(binary,"OK")]:
        label=("before-" if before else "after-")+note.stem
        actions=[f"open {first}",f"open {note}",f"shot {build}/failure-{label}.png"]
        if not before: actions+=["open-failure "+button,"click","source-bytes North","menu 7","quit?"]
        steps.write_text("\n".join(actions))
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
            capture_output=True,text=True,timeout=12)
        assert not result.returncode,result.stderr[-500:]
        if not before: assert str(missing) not in state.read_text()
    print("Missing recent and binary input passed")
