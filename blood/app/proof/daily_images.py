"""Check image viewing with the editor active and through the split preview menu."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    shutil.copy(Path(__file__).resolve().parents[2]/"spikes/page/moon.png", root/"moon.png")

    raw = "Intro\n\n![Moon](moon.png)\n\nEnd"
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"),
               SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    live = "inside-image\noption-click"
    for i, (mode, action, body, caption) in enumerate([
        (84, "to 430 300\nclick\nkey 9 0\nkey 13 0",raw,"Moon"),
        (59, live, raw, "Moon"), (0, "key 13 0", raw, "Moon"), (84, "menu 49", raw, "Moon"),
        (59, live, 'Intro\n\n![][logo]\n\n> [logo]: moon.png\n>   "Nested title"\n\nEnd', "Nested title"),
        (59, live, 'Intro\n\n![][logo]\n\n- [logo]: moon.png\n    "Nested title"\n\nEnd', "Nested title"),
    ]):
        note = root/f"lake{i}.md"
        note.write_text(body)
        for omit in (True, False):
            start = [f"open {note}", *([f"menu {mode}"] if mode else []), "reader-idle",
                     *(["writing-select 0 0"] if mode==59 else []), "picture closed"]
            finish = ["picture moon.png", f"info-has 160 × 80    {caption}", "key 27 0", "picture closed"]
            if mode:
                finish.append("carets 0,0")
            steps.write_text("\n".join(start + ([] if omit else [action]) + finish))
            run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env,
                                 capture_output=True, text=True, timeout=15)
            if omit:
                assert run.returncode == 1 and "FAILED picture moon.png" in run.stderr, run.stderr
            else:
                assert run.returncode == 0, (i, mode, run.stderr)
            assert note.read_text() == body
print("Read, Live and split images passed, including omitted actions")
