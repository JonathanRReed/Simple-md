"""Run only through tools/proofs. Use the app's offscreen frame and private profile."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

assert os.environ["MAC_SLOT_HELD"]
out=Path(__file__).resolve().parents[2]/"build/pictures"
out.mkdir(parents=True,exist_ok=True)
side=os.environ["NIGHT_SIDE"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    for theme in ["light","dark"]:
        note=root/"Harbor.md"
        note.write_text("# Harbor\n\nThree boats left before dawn.")
        profile=root/theme
        profile.mkdir()
        (profile/"config").write_text(f"appearance={theme}\nautosave=false\n")
        actions=[f"open {note}","at Harbor"]
        for width in [800,679,514]:
            path=out/f"toolbar-{width}-{theme}-{side}.png"
            actions.extend([f"resize {{{width}, 500}}","reader-idle"])
            if side=="after": actions.append(f"toolbar {width}")
            actions.extend([f"shot {path}.page.png",f"frame-picture {path}"])
        actions += ["cmd ,","section General",f"settings-picture {out}/settings-{theme}-{side}.png",
                    "settings-key 123","section Editing","settings-key 124","section General","settings-key 53"]
        if side=="after":
            actions+=["cmd n","tabs count 2","tabs windows 1","carets 0,0"]
        actions+=["cmd q","quit?"]
        steps=root/"steps"
        steps.write_text("\n".join(actions))
        run=subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),capture_output=True,text=True,timeout=18)
        if run.returncode: sys.exit(run.stderr[-750:])
        assert note.read_text()=="# Harbor\n\nThree boats left before dawn."
