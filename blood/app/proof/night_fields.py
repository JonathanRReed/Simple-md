"""Only via tools/proofs. Native Find does not exist in the headless driver."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from drive_cases import source

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    note = root/"Sea.md"
    raw = "猫9\r\n👨‍👩‍👦é 9\tשבת\n9"
    note.write_bytes(raw.encode())
    steps = root/"steps"
    actions = [f"open {note}"]
    for mode in (51,59,84):
        actions.extend([f"menu {mode}", "cmd-option f",
                        "literal 9", "matches 3 matches", source(raw),
                        "replace-all 七", "menu 79", source(raw.replace("9","七")),
                        "cmd z", source(raw), "cmd-shift Z", source(raw.replace("9","七")),
                        "cmd z", source(raw)])
    actions += ["cmd f", "literal 9", "matches 3 matches", "cmd b", source(raw), "menu 79"]
    steps.write_text("\n".join([*actions, "cmd q", "quit?"]))
    result = subprocess.run([sys.argv[1],"--window-drive",steps], capture_output=True,text=True,timeout=18,
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    if result.returncode:
        sys.exit(result.stderr)
    assert note.read_bytes()==raw.encode()
print("All three editors replaced and restored the generated text.")
