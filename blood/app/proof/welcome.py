"""Activate New on the welcome page using the rendered button's bounds."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    steps=root/"steps"
    modifier = "Ctrl+" if sys.platform in ("linux", "win32") else "⌘"
    steps.write_text(f"""info-has Drop a Markdown file
info-has {modifier}N
info-has {modifier}O
shot {root}/welcome.png
welcome-action new
click
carets 0,0
say
""")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=8,capture_output=True,text=True)
    assert run.returncode==0 and "ready true" in run.stderr,run.stderr[-600:]
    print("welcome keys, file-drop hint and New passed")

    # The system may reply while the pointer is already over a button.
    # Click where it was before the reply, without looking it up again.
    def delayed(name, actions, recent=False):
        folder = root/name
        profile = folder/"profile"
        profile.mkdir(parents=True)
        if recent:
            notes = [folder/"Pier.md", folder/"Cove.md"]
            for note in notes:
                note.write_text(note.stem)
            (profile/"state").write_text("".join(f"recent = 0 0 {note.as_posix()}\n" for note in notes))
        steps.write_text("\n".join(["window-size 860 700", "handler 0 check", *actions]))
        result = subprocess.run([sys.argv[1], "--headless-drive", steps], timeout=10,
            env=dict(env, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(folder)), capture_output=True, text=True)
        assert not result.returncode, (name, result.stderr[-600:])

    delayed("new", ["welcome-action new", "handler 1 other", "click", "carets 0,0",
                    "type First", "source-bytes First", "handler-calls query .md 5000"])
    # At this point a late reply used to put Pier under a click on Cove.
    delayed("recent", ["welcome Pier.md|Cove.md", "to 430 398", "handler 1 other", "click",
                       "source-bytes Cove", "handler-calls query .md 5000"], recent=True)
    windows = sys.platform == "win32" or os.getenv("SIMPLEMD_WINE_CLI")
    label = "Choose Default Apps…" if windows else "Set Default for Markdown and MDX"
    delayed("offer", ["info-has Drop a Markdown file here", "info-has New File", "at-button New File", "info-has Open File…",
                      "at-button Open File", "handler 1 other", "info-has "+label,
                      # The space between the link and Hide must not change the default.
                      "to 540 364", "click", "handler-calls query .md 5000",
                      "at-button "+label, "click", "info-has Setting default…"])
    print("Welcome labels and the gap before Hide passed")
