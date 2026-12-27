"""Use the inactive native window, two open editors and a disposable config."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    config = root/"profile/config"
    config.parent.mkdir()
    config.write_bytes(b"appearance = light\ntheme-light = github-light\n")
    for name in ("one", "two"):
        (root/f"{name}.md").write_text(name)
    steps = root/"steps"
    recovery = "pause\n"*18
    steps.write_text(f"""open {root}/one.md
menu 51
open {root}/two.md
menu 51
cmd ,
setting-is 0 1
setting 2 3
setting 0 2
setting 4 13
setting 5 0
setting 6 1
setting 7 0
all-preferences true 3 23 false true false
setting 3 1
typography 16 1
setting 3 0
typography 23 1
setting 8 1
setting 9 2
shot {root}/ready.png
pause
pause
pause
settings-issue Line 3
setting-is 0 1
all-preferences false 2 27 true false true
menu 9
setting-is 4 19
all-preferences false 2 29 true false true
shot {root}/patched.png
pause
pause
pause
setting-is 0 2
all-preferences true 1 18 true false true
shot {root}/updated.png
pause
pause
pause
settings-issue Config missing
typography 19 1
shot {root}/missing.png
{recovery}
typography 24 1
cmd q
quit?
""")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(config.parent), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    proc = subprocess.Popen([sys.argv[1], "--window-drive", steps], env=env)
    def wait(name):
        end = time.monotonic()+8
        while not (root/name).exists():
            assert proc.poll() is None and time.monotonic()<end, name
            time.sleep(.005)
    try:
        wait("ready.png")
        saved = config.read_text()
        for entry in ("mode = split","paper-size = letter","spellcheck = false","theme-dark = contrast-dark"):
            assert entry in saved, saved
        edit = (b"# keep\r\nappearance = LIGHT\r\nunknown = \"#\"\r\nbroken\r\n"
                b"theme-light = solarized-light\r\nreading-font-size=20 # first\r\n"
                b"reading-font-size = 27 # last")
        (root/"replacement").write_bytes(edit)
        os.replace(root/"replacement",config)
        wait("patched.png")
        assert config.read_bytes() == edit.replace(b"20",b"29").replace(b"27",b"29"), config.read_bytes()
        final = b"appearance=dark\ntheme-dark=github-dark\nreading-font-size=18"
        config.write_bytes(final)
        wait("updated.png")
        assert config.read_bytes() == final
        config.parent.rename(root/"removed")
        wait("missing.png")
        config.parent.mkdir(exist_ok=True)
        config.write_text("reading-font-size=24\n")
        assert proc.wait(timeout=8) == 0
        assert config.read_text()=="reading-font-size=24\n"
        for name in ("one", "two"):
            assert (root/f"{name}.md").read_text() == name
        print("Settings, two editors, atomic replacement, patch and in-place edit passed")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
