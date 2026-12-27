"""Check the captions AppKit draws on the eight pinned-tab label fixtures."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    profile = root/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave = false\n")
    actions = []
    for name in ["PLAN.md", "PLAN_ARCHIVE.md", "README.md", "case/Readme.md",
                 "document.md", "documentary.md", "one/README.md", "two/README.md"]:
        path = root/name
        path.parent.mkdir(exist_ok=True)
        path.write_text("North")
        actions.extend([f"open {path}", "menu 39"])
    out = Path(os.environ.get("READING_PICTURES",root))
    out.mkdir(exist_ok=True, parents=True)
    steps = root/"steps"
    actions.extend([f"shot {out}/labels.png.page.png", f"frame-picture {out}/labels.png",
                    "tabs fragments PLAN|PLAN_A|REA·3|Rea·4|doc·5|doc·6|REA·7|REA·8", "cmd q", "quit?"])
    steps.write_text("\n".join(actions))
    run = subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),timeout=20,
        capture_output=True,text=True)
    if run.returncode: sys.exit(run.stderr)
print("Eight pin captions passed")
