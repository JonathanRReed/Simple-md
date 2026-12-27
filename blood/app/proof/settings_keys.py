"""Use through tools/proofs. Drive the section selector and actual steppers."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    config=home/"config"
    config.write_text("appearance=light\nreading-line-height=1.50\n")
    note=root/"Pier.md"
    note.write_text("North")
    steps=root/"steps"
    def drive(commands):
        steps.write_text(f"open {note}\ncmd ,\n{commands}\ncmd q\nquit?\n")
        run=subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=tmp),timeout=14,text=True,capture_output=True)
        assert not run.returncode,run.stderr[-700:]
        return run.stderr
    log=drive(f"""section General
settings-toggle Less
config-actions {config}
settings-picture {Path.cwd()}/build/config-panel.png
settings-key 123
section Editing
settings-key 124
section General
settings-key 119
section Editing
settings-key 115
section General
settings-key 124
section Appearance
swatches
settings-picture {Path.cwd()}/build/appearance-panel.png
settings-key 124
section Text
settings-step 4
settings-step 11
settings-step 12
reading-layout 0 155 59
typography 20 1
settings-picture {Path.cwd()}/build/text-panel.png
settings-key 53
cmd ,
section Text""")
    for i in range(2):
        assert f"config action {i} {config}" in log,log
    assert "section = 2" in (home/"state").read_text()
    assert "reading-line-height=1.55" in config.read_text()
    drive("section Text\nsettings-key 123\nsection Appearance")
    assert "section = 1" in (home/"state").read_text()
