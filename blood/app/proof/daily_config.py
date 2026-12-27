"""Exercise repeated config warnings and a rejected write without changing permissions."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"North.md"
    note.write_text("North")
    steps=root/"steps"

    def check(key,config,actions,omitted=False):
        home=root/key
        home.mkdir()
        path=home/"config"
        path.write_bytes(config)
        steps.write_text("\n".join([f"open {note}",*actions,"at North","source-bytes North"]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),capture_output=True,text=True,timeout=15)
        assert path.read_bytes()==config and note.read_text()=="North"
        if omitted:
            assert run.returncode and "FAILED notice-is Could not save the config." in run.stderr,run.stderr
        elif run.returncode: sys.exit(key+" "+run.stderr)

    # The extra appearance setting would push the config over its one-million-byte ceiling.
    full=b"#"+b"x"*999997+b"\n"
    error="notice-is Could not save the config."
    check("omitted",full,[error],True)
    check("write",full,["menu 25",error,"info-has Could not save the config.","menu 34","menu 34"])
    for name,body,expected in [
        ("one",b"# Config\nbroken\n","1 config problem. Line 2: Expected key = value."),
        ("two",b"# Config\r\n\r\nbroken\r\ninvalid\r\n","2 config problems. Line 3: Expected key = value.")]:
        check(name,body,["notice-is "+expected,"info-has "+expected,"repeat-config","notice-is","info-lacks "+expected])
print("Config failure, warning count, line and duplicate suppression passed")
