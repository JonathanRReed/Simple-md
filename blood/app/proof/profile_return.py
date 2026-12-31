"""Remove a disposable profile between two reads, then quit on a size change."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    config = home/"config"
    config.write_text("reading-font-size=21\n")
    note = root/"Pier.md"
    note.write_text("North")
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    command = [sys.argv[1], "--headless-drive", steps, note]
    (home/"state").write_text("section = 2\n")
    retry = "reader-idle\n"*6
    steps.write_text(f"""typography 21 1
config-watch healthy
shot {root}/ready.png
wait-for-writer 1
reader-idle
typography 19 1
notice-is Config missing. Using defaults.
config-watch retry
shot {root}/missing.png
wait-for-writer 2
{retry}config-watch healthy
typography 23.5 1
menu 20
menu 9
menu 7
quit?
""")
    with subprocess.Popen(command, env=env, stderr=subprocess.PIPE, text=True) as proc:
        def wait(name):
            until = time.monotonic()+8
            while not (root/name).exists():
                assert proc.poll() is None and time.monotonic()<until, (name, proc.stderr.read()[-500:])
                time.sleep(.01)
        wait("ready.png")
        shutil.rmtree(home)
        (root/".writer-done1").touch()
        wait("missing.png")
        home.mkdir(exist_ok=True)
        restored = b"# keep\r\nreading-font-size=23.5\r\n"
        config.write_bytes(restored)
        (root/".writer-done2").touch()
        log = proc.communicate(timeout=12)[1]
        assert proc.returncode==0, log[-500:]
    assert config.read_bytes()==restored.replace(b"23.5", b"25.5"), config.read_bytes()
    steps.write_text("config-watch healthy\ntypography 25.5 1.2\nsource-bytes North\nmenu 7\nquit?\n")
    subprocess.run(command, env=env, check=True, timeout=10)
    assert "section = 2" in (home/"state").read_text().splitlines()
    assert note.read_text()=="North"
    print("Missing config, defaults, watch recovery and immediate quit passed")
