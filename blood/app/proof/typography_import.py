"""Never rewrite explicit typography after first launch or loss of an older profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.getenv("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"import-proof"
    home.mkdir()
    steps=home/"steps"
    def launch(dest):
        steps.write_text("import hidden\nmenu 7\nquit?\n")
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,HOME=str(home),
            SIMPLEMD_BLOOD_HOME=str(dest),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu"),
            capture_output=True,text=True,timeout=10)
        assert not p.returncode,p.stderr[-600:]
    fresh=home/"fresh"
    launch(fresh)
    assert "writing-font-size = 19" in (fresh/"config").read_text()
    explicit=b"# My preferences\r\nwriting-font-family=system-ui\nwriting-font-size=17\nwriting-line-height=1.65\ncontent-width=66"
    (fresh/"config").write_bytes(explicit)
    old=home/"Library/Application Support/SimpleMD"
    old.mkdir(parents=True)
    (old/"settings.json").write_text('{"theme":"dark","writingFontSize":21}')
    for dest in (fresh,home/"kept"):
        if dest!=fresh:
            dest.mkdir()
            (dest/"config").write_bytes(explicit)
        file=dest/"config"
        before=file.stat()
        launch(dest)
        assert file.stat().st_ino==before.st_ino and file.stat().st_mtime_ns==before.st_mtime_ns
        assert file.read_bytes()==explicit
    print("Fresh defaults, later custom typography and standalone config stayed intact.")
