"""Headless proof: words typed while a recovered note gets its first file still belong to that file after a crash."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
app = root / "app"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT", Path.home() / ".t3/projects/simple-md-blood")) / "cache/alone"
mirror = cache / hashlib.sha1(str(app).encode()).hexdigest()[:12]

subprocess.run([app / "alone", "check", "app"], check=True)
with candidate(mirror) as stage:
    # A slow disk leaves room to type during the save. The step types only once that save runs.
    p = stage / "pkg/store/native" / ("linux.c" if sys.platform == "linux" else "files.c")
    code = p.read_text()
    target = "int smd_publish("
    assert code.count(target) == 1
    p.write_text(code.replace(target, """#include <stdlib.h>
#include <unistd.h>
static int slow_publish(const char *, size_t, const char *, size_t, int);
int smd_publish(const char *a, size_t an, const char *b, size_t bn, int op) {
    if (getenv("SLOW_NAME") && bn > 8 && !memcmp(b + bn - 8, "Named.md", 8)) usleep(400000);
    return slow_publish(a, an, b, bn, op);
}
static int slow_publish("""))
    d = stage / "app/drive.blood"
    code = d.read_text()
    target = '        if what == "wait-for-writer" {'
    assert code.count(target) == 1
    d.write_text(code.replace(target, """        if what=="save-type" {
            let d=std.hot.box_take<Desk>(id)
            let sent=d.play(mut at,mut papers,"menu","52",jobs)
            std.hot.box_put<Desk>(id,move d)
            for _ in 0..10 { let _=round(id,mut papers,jobs,news,io,0); Mac.pump(0.01) }
            d=std.hot.box_take<Desk>(id)
            let k=d.driver_pane()
            let running=d.panes[k].path==""
            let typed=d.play(mut at,mut papers,"type",rest,jobs)
            std.hot.box_put<Desk>(id,move d)
            if !sent || !typed || !running { std.sys.Stdio.eprintln("FAILED ${line}"); return 1 }
            for _ in 0..80 { let _=round(id,mut papers,jobs,news,io,0); Mac.pump(0.01) }
            settle(id,mut papers,jobs,news,io)
            continue
        }
""" + target))
    exe = stage / "typed-while-naming"
    subprocess.run([root / "bloodw", "build", "app.main", "--release", "-o", exe], cwd=stage, check=True)

    with tempfile.TemporaryDirectory(dir=stage) as tmp:
        guard = Path(tmp).resolve() / "guard"
        guard.mkdir()
        home = Path(tmp) / "home"
        home.mkdir()
        (home / "config").write_text("autosave = false\n")
        named = guard / "Named.md"
        steps = Path(tmp) / "steps"
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu",
                   SLOW_NAME="1")

        def drive(actions, *args, data=b""):
            steps.write_text("\n".join(actions) + "\n")
            run = subprocess.run([exe, "--headless-drive", steps, *args], env=env, input=data, capture_output=True, timeout=30)
            err = run.stderr.decode("utf-8", "replace")
            assert run.returncode == 0 and "FAILED" not in err, (run.returncode, err[-800:])
            return err

        # Each run ends without closing the note, like a crash.
        drive(["in-read", "menu 51", "writing-select 3 3", "type !", "reader-idle"], "-", data=b"One")
        drive(["reader-idle", "menu 51", "writing-select 4 4", f"panel {named}", "save-type  two", "reader-idle",
               "source-bytes One! two", "edited 1"])
        assert named.read_bytes() == b"One!", named.read_bytes()
        seen = drive(["reader-idle", "source-bytes One! two", "say", f"open {named}", "reader-idle", "menu 60",
                      "reader-idle", "edited 0", "menu 7", "quit?"])
        assert "file Named.md" in seen, seen
        assert named.read_bytes() == b"One! two", named.read_bytes()
print("Words typed while a recovered note gets its first file come back for that file.")
