"""Run via tools/proofs with a disposable profile and a generated note."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder).resolve()
    home = root/"profile"
    home.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    note = root/"Ferry.md"
    note.write_text("North pier")
    config = home/"config"
    steps = root/"steps"

    def drive(actions):
        steps.write_text(f"open {note}\n{actions}\ncmd q\nquit?\n")
        result = subprocess.run([sys.argv[1],"--window-drive",steps],env=env,
                                capture_output=True,text=True,timeout=18)
        assert result.returncode == 0, result.stderr[-600:]
        assert note.read_text() == "North pier"

    config.write_text("appearance=system\ntheme-light=github-light\ntheme-dark=solarized-dark\n")
    second = root/"South.md"
    second.write_text("South pier")
    drive(f"""menu 51
open {second}
menu 51
appearance light
all-preferences false 1 19 true false true
appearance dark
all-preferences true 2 19 true false true
cmd ,
setting 0 1
all-preferences false 1 19 true false true
appearance light
setting 0 2
all-preferences true 2 19 true false true""")
    assert "appearance=dark" in config.read_text()
    config.write_text("appearance=light\nvim=maybe\nwrong\n")
    drive("cmd ,\nsettings-issue 2 config problems. Line 2: Expected true or false for vim.")
