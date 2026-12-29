"""Forced SIGKILL stops around clicking Don't Save and Save on unsaved notes (Linux & macOS)."""
import hashlib
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile

from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
app = root / "app"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT", Path.home() / ".t3/projects/simple-md-blood")) / "cache/alone"
mirror = cache / hashlib.sha1(str(app).encode()).hexdigest()[:12]
is_linux = sys.platform == "linux"


def install(stage):
    def patch(name, old, new):
        p = stage / name
        source = p.read_text()
        assert old in source, (name, old)
        p.write_text(source.replace(old, new, 1))

    patch("app/native.blood", "    fn start(", '    fn arm() = "sm_arm"\n    fn mark_point(kind: u32) = "sm_mark_point"\n    fn start(')
    patch(
        "app/drive.blood",
        '        if what == "benchmark-picker"',
        '''        if what == "arm" { Mac.arm(); continue }
        if what == "benchmark-picker"''',
    )
    # Record explicit boundaries right before and right after the user clicks close_choice.
    patch(
        "app/editor.blood",
        'let choice = if o.headless && !o.headless_close_choices.is_empty() {',
        '''Mac.mark_point(1)
            let choice = if o.headless && !o.headless_close_choices.is_empty() {''',
    )
    patch(
        "app/editor.blood",
        'if choice == 2 { discard = .Some(rev) }',
        '''Mac.mark_point(2)
            if choice == 2 { discard = .Some(rev) }''',
    )

    c_rel = "pkg/store/native/linux.c" if is_linux else "pkg/store/native/files.c"
    p = stage / c_rel
    body = p.read_text()
    extra = r'''
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
static atomic_int step;
static atomic_int armed;
void sm_arm(void) { armed = 1; }
static void point(const char *name) {
    if (!armed) return;
    int n = ++step;
    fprintf(stderr, "boundary %d %s\n", n, name);
    fflush(stderr);
    if (getenv("STOP_AT") && n == atoi(getenv("STOP_AT"))) raise(SIGKILL);
}
void sm_mark_point(uint32_t kind) {
    if (kind == 1) point("before_click");
    else if (kind == 2) point("after_click");
}
'''
    for name, args in re.findall(r'^int smd_(\w+)\(([^)]*)\) \{', body, re.M):
        if name not in ("create", "write", "flush", "metadata", "publish", "remove", "sync", "claim", "verify_name", "remove_version", "lock_dir"):
            continue
        values = ",".join(re.findall(r'(\w+)(?:,|$)', args))
        body = body.replace(f"int smd_{name}(", f"static int test_{name}(", 1)
        extra += f'''int smd_{name}({args}) {{
    int rc = test_{name}({values});
    if (rc >= 0) point("{name}");
    return rc;
}}
'''
    p.write_text("static void point(const char *);\n" + body + extra)


def run_case(exe, action, stop):
    with tempfile.TemporaryDirectory(dir=exe.parent) as temp:
        cwd = Path(temp) / "session-proof"
        cwd.mkdir(mode=0o700)
        settings = Path(temp) / "home"
        settings.mkdir()
        # Autosave ON: unsaved notes still ask and still protect their journal around the click.
        (settings / "config").write_text("autosave = true\n")
        env = dict(
            os.environ,
            SIMPLEMD_BLOOD_EDIT_ONLY=str(cwd),
            SIMPLEMD_BLOOD_HOME=str(settings),
            SIMPLEMD_BLOOD_DRAW="cpu",
        )
        script = cwd / "steps"
        bound = cwd / "bound.md"
        args = []
        if action == "discard_untitled":
            script.write_text(
                "\n".join([
                    "menu 3",
                    "reader-idle",
                    "type Keep until clicked",
                    "reader-idle",
                    "close-choice discard",
                    "arm",
                    "menu 101",
                    "reader-idle",
                    "tab-count 1",
                    "menu 7",
                    "quit?",
                ]) + "\n"
            )
        elif action == "save_bound":
            args = [str(bound)]
            script.write_text(
                "\n".join([
                    "reader-idle",
                    "writing-select 0 0",
                    "type Bound payload",
                    "reader-idle",
                    "close-choice save",
                    "arm",
                    "menu 101",
                    "reader-idle",
                    "tab-count 0",
                    "menu 7",
                    "quit?",
                ]) + "\n"
            )
        else:
            raise AssertionError(action)

        result = subprocess.run(
            [exe, "--headless-drive", script, *args],
            env=dict(env, STOP_AT=str(stop)),
            capture_output=True,
            text=True,
            timeout=20,
        )
        points = re.findall(r'^boundary (\d+) (\w+)', result.stderr, re.M)
        assert result.returncode == (-signal.SIGKILL if stop else 0), (action, stop, result.returncode, result.stderr[-800:])

        logdir = cwd / "log"
        logdir.mkdir(mode=0o700, exist_ok=True)
        drafts = []
        for item in sorted((cwd / ".drafts").glob("draft-*.smd")):
            log = logdir / item.name
            item.rename(log)
            data = subprocess.run([exe, "--journal-read"], env=env, capture_output=True, timeout=8)
            if data.returncode == 0:
                drafts.append(data.stdout)
            else:
                assert action == "save_bound" and log.stat().st_size == 0, (action, stop, log.stat().st_size, data.stderr)
            log.unlink()

        names = [name for _, name in points]
        if action == "discard_untitled":
            assert "before_click" in names, points
            # Before remove completes (including before_click and after_click before remove),
            # the recovery draft MUST still recover the exact bytes.
            if "remove" not in names:
                assert drafts == [b"Keep until clicked"], (action, stop, names, drafts)
            else:
                assert drafts == [], (action, stop, names, drafts)
            # And no remove may EVER happen before after_click!
            if "remove" in names:
                assert names.index("after_click") < names.index("remove"), names
        elif action == "save_bound":
            disk = bound.read_bytes() if bound.exists() else None
            assert disk in (None, b"Bound payload"), (action, stop, disk)
            # At EVERY forced stop, either the bound file has the exact bytes or recovery still has them!
            assert b"Bound payload" in drafts + ([disk] if disk is not None else []), (action, stop, names, drafts, disk)
            if not stop:
                assert disk == b"Bound payload" and drafts == [], (disk, drafts)
        return points


subprocess.run([app / "alone", "check", "app"], check=True)
with candidate(mirror) as stage:
    install(stage)
    exe = stage / "probe"
    subprocess.run([root / "bloodw", "build", "app.main", "--release", "-o", exe], cwd=stage, check=True)
    for action in ("discard_untitled", "save_bound"):
        trace = run_case(exe, action, 0)
        assert trace, action
        print(action, trace, flush=True)
        for i, (n, name) in enumerate(trace, 1):
            assert int(n) == i
            got = run_case(exe, action, i)
            assert got == trace[:i], (action, i, name, got, trace[:i])
        print(action, len(trace), "forced stops passed", flush=True)
