"""Run a mixed batch and check that rejected inputs leave the disk alone."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from fixtures import nonregular

assert os.environ["MAC_SLOT_HELD"]
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    note=root/"Pier.md"
    note.write_text("# North\n\nArrival")
    steps=root/"steps"
    steps.write_text("at Arrival\nsay\n")
    broken=root/"dangling.md"
    broken.symlink_to(root/"absent.md")
    pipe=root/"stream.md"
    nonregular(pipe)
    def reject(status,*args):
        result=subprocess.run([exe,"--headless-drive",steps,*args],cwd=root,env=env,capture_output=True,
                              input=b"",timeout=6)
        assert result.returncode==status and result.stderr, result
        return result.stderr.decode()
    assert "dangling.md" in reject(1,broken) and broken.is_symlink() and not (root/"absent.md").exists()
    log=reject(1,pipe,note,broken)
    assert "non-regular" in log and "file Pier.md ready true" in log and "dangling.md" not in log,log
    for flags in [("--wait","--follow"),("--follow","--wait")]:
        assert "option" in reject(2,*flags,note).lower()
    reject(2,"Pier.md#"+"é"*2049)
    assert "Unknown heading" in reject(1,"Pier.md#"+"é"*2048)
    assert note.read_text()=="# North\n\nArrival"
    print("mixed batch, nonregular input, dangling link, flags and heading boundary passed")
