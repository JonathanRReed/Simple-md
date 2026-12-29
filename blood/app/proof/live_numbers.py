"""Compare offscreen Live and Source frames with every Source layout setting."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Note.md"
    body = "# Harbor\n\n"+"The ferry crosses the lake. "*15+"\n\nLast stop."
    note.write_bytes(body.encode("utf-8"))
    frames = {}
    for numbers in ("true", "false"):
        for wrap in ("true", "false"):
            profile = root/f"{numbers}-{wrap}"
            profile.mkdir()
            (profile/"config").write_text(f"source-line-numbers = {numbers}\nsource-wrap = {wrap}\n"
                                          "ui-motion = off\nautosave = false\n")
            steps = profile/"steps"
            steps.write_text(f"""open {note}
size 500 640
menu 51
{"info-has" if numbers == "true" else "info-lacks"} 1
caret-phase on
shot {profile}/source.png
menu 59
live-wrapped
info-lacks 1
caret-phase on
shot {profile}/live.png
caret-phase off
shot {profile}/hidden.png
""")
            subprocess.run([sys.argv[1], "--headless-drive", steps], check=True, timeout=12,
                           env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                                    SIMPLEMD_BLOOD_DRAW="cpu"))
            for mode in ("source", "live", "hidden"):
                frame = (profile/f"{mode}.png").read_bytes()
                assert frame.startswith(b"\x89PNG") and len(frame)>10000
                frames.setdefault(mode, set()).add(frame)
    assert note.read_text()==body
    assert len(frames["source"])==4 and len(frames["live"])==1, {k:len(v) for k,v in frames.items()}
    assert len(frames["hidden"])==1 and frames["hidden"]!=frames["live"]
    print("Four distinct Source layouts, identical wrapped Live frames in each caret phase")
