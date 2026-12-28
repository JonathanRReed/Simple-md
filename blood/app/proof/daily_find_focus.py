"""Run through tools/proofs. Use the actual field editor and native menu commands."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    note = root/"Note.md"
    note.write_text("one two three")
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    for omit in [True, False]:
        actions = [f"open {note}", "menu 51", "source-drag 0 3", "cmd f", "field-insert two", "field-value two"]
        if not omit:
            actions += ["cmd z"]
        actions += ["field-value one", "editor-value one two three", "cmd-shift Z", "field-value two",
                    "menu-check 62 0 0 0 Bold", "cmd b", "menu 62", "editor-value one two three",
                    "field-value two", "menu 13", "menu 10", "table-board two", "menu 57", "field-value",
                    "menu 12", "field-value two", "menu 13", "menu 57", "field-value", "menu-check 162 1 0 0 Paste as Plain Text", "invoke 162", "field-value two",
                    "editor-value one two three", "menu 79",
                    "menu-check 62 1 0 0 Bold", "cmd q", "quit?"]
        steps.write_text("\n".join(actions))
        run = subprocess.run([sys.argv[1], "--window-drive", steps],env=env,timeout=18,capture_output=True,text=True)
        if "active 1" in run.stderr:
            sys.exit(run.stderr)
        if omit:
            assert run.returncode==1 and "FAILED field-value one" in run.stderr, run.stderr
        else:
            assert run.returncode==0, run.stderr
        assert note.read_text()=="one two three"
print("Find field history and retained selection passed")
