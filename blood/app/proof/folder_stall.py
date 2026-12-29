"""Headless proof: a hanging disk save in folder A (holding folder A's lock) never blocks saving in folder B."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
app = root / "app"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT", Path.home() / ".t3/projects/simple-md-blood")) / "cache/alone"
mirror = cache / hashlib.sha1(str(app).encode()).hexdigest()[:12]

subprocess.run([app / "alone", "check", "app"], check=True)
with candidate(mirror) as stage:
    p = stage / "pkg/store/native" / ("linux.c" if sys.platform == "linux" else "files.c")
    code = p.read_text()
    target = "int smd_sync(const char *s, size_t n) {"
    assert target in code
    # Stall smd_sync ONLY for folder A (while save_unless_stopped holds folder A's advisory lock).
    code = code.replace(target, '''int smd_sync(const char *s, size_t n) {
    if (getenv("STALL_DIR") && getenv("STALL_HOLD") && n == strlen(getenv("STALL_DIR")) && !memcmp(s, getenv("STALL_DIR"), n)) {
        fprintf(stderr, "folder-a-stalled\\n");
        for (int i = 0; i < 800 && access(getenv("STALL_HOLD"), F_OK) == 0; ++i) usleep(10000);
    }''', 1)
    p.write_text(code)
    d = stage / "app/drive.blood"
    d.write_text(d.read_text().replace("        let waits = d.waits()", """        let waits = d.waits()
        let any_waiting = for p in d.panes { if p.editor.waiting { break true } } else { false }
        if any_waiting {
            wait = 100
            let cur = d.driver_pane()
            waits = !d.panes.is_empty() && !d.panes[cur].editor.waiting && d.panes[cur].waits()
        }"""))
    exe = stage / "folder-stall"
    subprocess.run([root / "bloodw", "build", "app.main", "--release", "-o", exe], cwd=stage, check=True)

    with tempfile.TemporaryDirectory(dir=stage) as tmp:
        base = Path(tmp) / "edit-root"
        dir_a = base / "folder-a"
        dir_b = base / "folder-b"
        dir_a.mkdir(parents=True)
        dir_b.mkdir(parents=True)
        note_a = dir_a / "a.md"
        note_b = dir_b / "b.md"
        note_a.write_text("orig-a")
        note_b.write_text("orig-b")
        hold = base / "hold"
        hold.touch()
        home = Path(tmp) / "home"
        home.mkdir()
        (home / "config").write_text("autosave = false\n")
        steps = base / "steps"
        # Open note A, edit and start save (stalls in smd_sync holding dir_a's flock).
        # Then open note B in folder B, edit, save, and verify B hits disk while A is still stalled!
        steps.write_text(f"""open {note_a}
menu 51
type a-edit-
menu 52
say
open {note_b}
say
menu 51
type b-edit-
menu 52
say
wait-for-writer
""")
        env = dict(
            os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(base),
            STALL_DIR=str(dir_a.resolve()),
            STALL_HOLD=str(hold),
        )
        t_stalled = None
        b_saved_ms = None
        with subprocess.Popen([str(exe), "--headless-drive", str(steps)], env=env, stderr=subprocess.PIPE, text=True) as child:
            try:
                log = []
                for line in child.stderr:
                    log.append(line)
                    if "folder-a-stalled" in line:
                        t_stalled = time.monotonic()
                        # Wait up to 4 s for folder B to save completely while folder A is STILL stalled.
                        # Note: folder A takes 1.0 s to enter .Slow so the driver can advance to folder B.
                        deadline = t_stalled + 4.0
                        while time.monotonic() < deadline:
                            if note_b.read_text() == "b-edit-orig-b":
                                b_saved_ms = (time.monotonic() - t_stalled) * 1000.0
                                break
                            time.sleep(0.01)
                        if b_saved_ms is None:
                            hold.unlink(missing_ok=True)
                            (base / ".writer-done").touch()
                            rest = child.communicate(timeout=10)[1]
                            raise AssertionError(
                                f"Folder B blocked by Folder A stall! note_b={note_b.read_text()!r}\n"
                                + "".join(log) + rest
                            )
                        # Verify folder A is still stalled (hold file still exists), then release it.
                        assert hold.exists()
                        hold.unlink()
                        (base / ".writer-done").touch()
                assert child.wait(timeout=15) == 0, "".join(log)
            finally:
                hold.unlink(missing_ok=True)
                if child.poll() is None:
                    child.kill()
        assert t_stalled is not None, "Folder A never entered stalled smd_sync"
        assert note_a.read_text() == "a-edit-orig-a", note_a.read_text()
        assert note_b.read_text() == "b-edit-orig-b", note_b.read_text()
        print(f"folder_stall passed: folder B saved in {b_saved_ms:.1f} ms while folder A held lock", flush=True)
