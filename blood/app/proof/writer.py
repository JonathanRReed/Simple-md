"""Keep writing while an inactive window follows a locked file."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
print("load", os.getloadavg(), flush=True)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root/"note.md"
    initial = b"# Log\n\n" + b"A line of text.\n\n"*140
    path.write_bytes(initial)
    steps = root/"steps"
    steps.write_text(f"""open {path}
menu 44
menu 43
shot {root}/ready.png
pause
pause
pause
pause
state
menu 51
say
menu 42
say
menu 44
cmd q
quit?
""")
    proc = subprocess.Popen([sys.argv[1], "--window-drive", steps], text=True,
                            env=dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=tmp,
                                     SIMPLEMD_BLOOD_HOME=tmp+"/settings"),
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic()+5
        while not (root/"ready.png").exists():
            assert proc.poll() is None and time.monotonic()<deadline
            time.sleep(.002)
        start = time.monotonic()
        count = 0
        while time.monotonic() - start < .38:
            if count % 32 == 0:
                (root/"new").write_bytes(initial + f"Update {count}\n\n".encode())
                os.replace(root/"new",path)
            else:
                with path.open("ab") as stream:
                    stream.write(b"New line.\n\n")
            count += 1
        with path.open("ab") as stream:
            stream.write(b"The end.\n")
        expected = path.read_bytes()
        log = proc.communicate(timeout=8)[0]
        print(count, "writes",len(expected),"bytes",log,flush=True)
        assert proc.returncode == 0 and path.read_bytes() == expected
        assert f"review locked true following true changed true tail 0.0 bytes {len(expected)}" in log
        assert "Unlock review to edit this file." in log
        assert "review locked true following true changed false" in log
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
