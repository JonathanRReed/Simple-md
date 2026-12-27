"""Time launch through opening a generated document, state inspection and exit."""
import os, pathlib, subprocess, sys, tempfile, time

with tempfile.TemporaryDirectory() as folder:
    root = pathlib.Path(folder)
    source = root / "open.md"
    source.write_text("# Heading\n\nA short **paragraph**.\n")
    steps = root / "steps"
    steps.write_text(f"panel {source}\ncmd o\nstate\nclose\ncmd q\nquit?\n")
    os.environ["SIMPLEMD_BLOOD_HOME"] = folder
    start = time.monotonic()
    result = subprocess.run([sys.argv[1], "--window-drive", steps], timeout=6,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = time.monotonic() - start
    log = result.stdout
    if result.returncode:
        # Let tools/proofs see "active 1" and retry a foreground launch.
        sys.stderr.buffer.write(log)
        sys.exit(result.returncode)
    assert b"visible 1" in log and b"open.md" in log, log
    with open("build/open.times", "a") as f:
        print(elapsed, file=f)
