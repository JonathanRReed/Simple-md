"""Run through tools/proofs with a missing family and local menu choices."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder).resolve()
    home=root/"profile"
    home.mkdir()
    config=home/"config"
    config.write_text('reading-font-family = "Missing Ferry Font"\n')
    (root/"note.md").write_text("# Crossing\n\nThe last ferry.")
    steps=root/"steps"
    steps.write_text(f"""open {root}/note.md
cmd ,
font-list Missing Ferry Font
setting 10 2
setting-is 10 2
settings-toggle Less
setting 18 4
setting 19 1
setting-is 18 4
setting-is 19 1
settings-fit
""")
    subprocess.run([sys.argv[1],"--window-drive",steps],check=True,timeout=15,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home)))
    for expected in ["reading-font-family = georgia","writing-font-family = helvetica","code-font-family = menlo"]:
        assert expected in config.read_text(),config.read_text()
