"""Check location suffixes with --follow and a real --wait caller reading a pipe."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    profile = root/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu", SIMPLEMD_BLOOD_CALLER_TEST="1")
    steps = root/"steps"
    command = [exe, "--headless-drive", steps]
    note = root/"Pier.md"
    note.write_text("# Port\n\nEast\n\n"+"Walk.\n\n"*120+"# Harbor\n\n"+"Stay.\n\n"*120)
    failures = []
    for suffix, actions in [(":3:7", "layout-options 1 0\ncarets 8,8"),
                            ("#harbor", "in-read\nat Harbor\noff-page Port")]:
        steps.write_text(actions)
        p = subprocess.run([*command, "--follow", str(note)+suffix], env=env, capture_output=True, timeout=8)
        if p.returncode:
            failures.append((suffix, p.stderr[-400:]))
    bad = subprocess.run([*command, "--wait", "-"], env=env, input=b"\xff", capture_output=True, timeout=8)
    assert bad.returncode == 1 and b"UTF-8" in bad.stderr, bad.stderr
    ready = root/"ready.png"
    closed = root/"closed.png"
    steps.write_text("\n".join(["wait-source", "source-bytes North🌙␊", "close-choice cancel", "menu 101",
        "reader-idle", "wait-source", f"shot {ready}", "wait-for-writer",
        "menu 3", "menu 188", "wait-source", "close-choice discard", "menu 101",
        "reader-idle", f"shot {closed}", "wait-for-writer 2", "menu 7", "quit?"]))
    with subprocess.Popen([*command, "--wait", "--stdin-name", "note.mdx", "-"], env=env,
                          stdin=subprocess.PIPE, stderr=subprocess.PIPE) as caller:
        caller.stdin.write("North🌙\n".encode())
        caller.stdin.close()
        end = time.monotonic()+8
        while not ready.exists() and caller.poll() is None and time.monotonic()<end:
            time.sleep(.01)
        waiting = ready.exists() and caller.poll() is None
        (root/".writer-done").touch()
        # The caller must finish even though a second tab is holding the reader open.
        try:
            result = caller.wait(timeout=8)
        finally:
            (root/".writer-done2").touch()
        log = caller.stderr.read()
        if result or not waiting or not closed.exists() or b"FAILED" in log:
            failures.append(("stdin", log[-400:]))
    assert not failures, failures
    print("Follow opened both locations. Wait kept the pipe text through a cancelled close.")
