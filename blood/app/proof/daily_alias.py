"""The tab keeps the name of the link the user opened."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    target = root/"destination.md"
    target.write_text("# Destination")
    alias = root/"alias.md"
    alias.symlink_to(target)
    steps = root/"steps"
    for path in [target, alias]:
        steps.write_text(f"open {path}\nat Destination\nmenu 194\nchoices alias.md")
        run = subprocess.run([sys.argv[1],"--headless-drive",steps],timeout=15,capture_output=True,text=True,
            env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/("profile-"+path.name)), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
        if path == target:
            assert run.returncode==1 and "FAILED choices alias.md" in run.stderr, run.stderr
        else:
            assert run.returncode==0, run.stderr
    assert alias.is_symlink() and target.read_text()=="# Destination"
print("Alias name and real name control passed")
