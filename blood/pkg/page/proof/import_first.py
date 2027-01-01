"""Linux only. Hold the worker's file read until the reader submits an actual screenshot."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import time

assert sys.platform == "linux" and os.environ["MAC_SLOT_HELD"]
root = Path.cwd()
sys.path.insert(0, str(root / "app/proof"))
from instrument import candidate

project = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home() / ".t3/projects/simple-md-blood"))
mirror = project / "cache/alone" / hashlib.sha1(str(root / "app").encode()).hexdigest()[:12]
print("Load", os.getloadavg(), flush=True)
subprocess.run(["app/alone", "check", "app"], check=True)
with candidate(mirror) as stage, tempfile.TemporaryDirectory() as temp:
    src = stage / "app/linux/read.c"
    old = src.read_text()
    signature = "int64_t sm_local_target("
    assert old.count(signature) == 1
    insertion = old.index("{", old.index(signature)) + 1
    hold = r'''
    if (m == 7 && !memcmp(path, "slow.md", 7) && cap && getenv("MDX_WAIT")) {
        FILE *signal = fopen(getenv("MDX_WAIT"), "w");
        if (!signal) abort();
        fclose(signal);
        for (int i = 0; access(getenv("MDX_GO"), F_OK); ++i) {
            if (i == 5000) abort();
            usleep(1000);
        }
    }
'''
    # Pause after the first read, when the descriptor and original size
    # are already known. The helper edits only its private source copy.
    after = "used += (size_t)got;"
    at = old.index(after, insertion) + len(after)
    pause = hold.replace('"slow.md"', '"race.ts"')
    src.write_text(old[:insertion] + hold + old[insertion:at] + pause + old[at:])
    subprocess.run([root / "bloodw", "build", "app.main", "--release", "-o", "barrier"], cwd=stage, check=True)
    site = Path(temp)
    note = site / "guide.mdx"
    note.write_text("import Part from './slow.md'\n\n# Harbor\n\n<Part />\n")
    (site / "slow.md").write_text("Arrivals at the pier\n" * 15)
    steps = site / "steps"
    steps.write_text(f"open {note}\nat Harbor\nsay\nshot {site}/first.png\nreader-idle\nshot {site}/second.png\n")
    wait, go = site / "held", site / "release"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(site / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(site),
               MDX_WAIT=str(wait), MDX_GO=str(go))
    with subprocess.Popen([stage / "barrier", "--headless-drive", steps], env=env,
                          stderr=subprocess.PIPE, text=True) as app:
        try:
            until = time.monotonic() + 4
            while time.monotonic() < until and app.poll() is None:
                if wait.exists() and (site / "first.png").exists() and (site / "first.png").read_bytes().endswith(b"IEND\xaeB`\x82"):
                    break
                time.sleep(.01)
            else:
                raise AssertionError("No complete first frame during import")
        finally:
            go.touch()
            _, log = app.communicate(timeout=10)
            print(log[-600:])
    assert app.returncode == 0 and "ready true" in log
    assert (site / "first.png").read_bytes() != (site / "second.png").read_bytes()
    print("The reader drew Harbor while the import was blocked and redrew after release")

    (site / ".git").mkdir()
    (site / ".git/HEAD").write_text("ref: refs/heads/main\n")
    note.write_text("import Part from '!!raw-loader!@site/race.ts'\n\n<Snippet source={Part} />")
    file = site / "race.ts"
    outside = stage / "outside.ts"
    outside.write_text("OUTSIDE_FIXTURE")
    for action in ("grow", "link"):
        wait.unlink()
        go.unlink()
        dest = site / (action + ".html")
        file.write_text("ORIGINAL_FIXTURE")
        with subprocess.Popen([stage / "barrier", "--headless-render", note, dest, "--html"], env=env) as app:
            try:
                until = time.monotonic() + 4
                while not wait.exists() and app.poll() is None and time.monotonic() < until:
                    time.sleep(.005)
                assert wait.exists(), action
                if action == "grow":
                    with file.open("ab") as f:
                        f.write(b"GROWN_FIXTURE" * 12000)
                else:
                    file.unlink()
                    file.symlink_to(outside)
            finally:
                go.touch()
                app.wait(timeout=10)
        assert app.returncode == 0
        page = dest.read_text()
        assert "OUTSIDE_FIXTURE" not in page and "GROWN_FIXTURE" not in page
        if action == "grow":
            assert "ORIGINAL_FIXTURE" not in page and "Missing" in page
        else:
            assert "ORIGINAL_FIXTURE" in page or "Missing" in page
    print("Growth and replacement by a link after the first read passed")
