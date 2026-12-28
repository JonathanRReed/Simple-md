"""Queue python3 -B pkg/paint/keys.py from blood. Each launch uses tools/proofs.

KEY_PARAGRAPHS=1 breaks the single paragraph every eight lines. KEY_SCROLL=1
adds a reader sweep and idle interval. KEY_SCALE and KEY_THEME default to 2x
and light. KEY_BUILD_ONLY=1 prepares the binary for separately queued cases.
KEY_SHAPE selects line, list, code, table, quotes or brackets.
"""

import hashlib
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
app = root / "app"
exe = root / "build/keys"
sys.path.insert(0, str(app / "proof"))


def build(instrument=None, prepare=None):
    import life
    from instrument import candidate

    cache = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home() / ".t3/projects/simple-md-blood"))
    mirror = cache / "cache/alone" / hashlib.sha1(str(app).encode()).hexdigest()[:12]
    subprocess.run([app / "alone", "check", "app"], check=True)
    with candidate(mirror) as stage:
        if prepare:
            prepare(stage)

        def patch(name, old, new):
            path = stage / "app" / name
            text = path.read_text()
            assert old in text, old
            path.write_text(text.replace(old, new, 1))

        patch(
            "native/app.m",
            "#include <fcntl.h>",
            '#include <fcntl.h>\n#include "measure.inc"',
        )
        life.install(app, stage, patch)
        # setFrameSize reads the real display scale again after the injected
        # backing change. Keep the requested scale through that resize.
        patch(
            "../pkg/ui/mac/shell_mac.m",
            "float bs = (float)s->window.backingScaleFactor;",
            "extern float probeScale; float bs = probeScale ?: (float)s->window.backingScaleFactor;",
        )
        patch(
            "../pkg/ui/mac/shell_mac.m",
            "    uint64_t mus = ui_metal_render_frame(",
            """    extern float probeScale;
    if (probeScale && probeScale != s->scale) abort();
    uint64_t mus = ui_metal_render_frame(""",
        )
        patch(
            "native/life.inc",
            "void sm_resize(unsigned stage) {",
            """static uint64_t began;
uint64_t sm_began(void) { return began; }
void sm_resize(unsigned stage) {
    if (stage==1) began=blood_ui_now_ns();""",
        )
        patch("native.blood", "fn start(", 'fn began() -> u64 = "sm_began"\n    fn start(')
        patch(
            "native.blood",
            "fn start(",
            'fn mark(stage: u32) = "sm_mark"\n    fn start(',
        )
        patch("native/app.m", '[step isEqual:@"stroke"]', '[step hasSuffix:@"stroke"]')
        patch(
            "native/app.m",
            "NSEvent *e = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0",
            'NSEvent *e = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:([step hasPrefix:@"shift"] ? NSEventModifierFlagShift : 0)',
        )
        patch(
            "drive.blood",
            '        if what == "benchmark-picker"',
            Path(__file__).with_suffix(".in").read_text() + '        if what == "benchmark-picker"',
        )
        patch(
            "../pkg/ui/mac/paint.inc",
            'fprintf(stderr,"shown',
            'if (getenv("KEY_DEBUG")) fprintf(stderr,"shown',
        )
        patch(
            "../pkg/ui/mac/paint.inc",
            "    int origin=0;",
            r"""    if (getenv("KEY_DEBUG")) fprintf(stderr,"damage %zu %d %d\n",area,next.w,next.h);
    int origin=0;""",
        )
        if instrument:
            instrument(stage, patch)
        subprocess.run(
            [root / "bloodw", "build", "app.main", "--release",
             *(["--opt", os.environ["KEY_OPT"]] if os.getenv("KEY_OPT") else []), "-o", "keys"],
            cwd=stage,
            check=True,
        )
        shutil.copy(stage / "keys", exe)


def run():
    size, width, scale, theme = os.environ["KEY_CASE"].split()
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        note = Path(tmp) / "note.md"
        line = b"The cabin stands beside the lake.\n"
        if os.getenv("KEY_PARAGRAPHS"):
            line = line * 8 + b"\n"
        original = (line * (int(size) // len(line) + 1))[: int(size)]
        shape = os.getenv("KEY_SHAPE", "paragraphs" if os.getenv("KEY_PARAGRAPHS") else "single")
        at = 0
        if shape == "line":
            original = b"a" * int(size)
        elif shape == "list":
            original, at = b"- item\n" * 100000, 3
        elif shape == "code":
            original, at = b"```\n" + original + b"\n```\n", 5
        elif shape == "table":
            original, at = b"|a|b|\n|-|-|\n" + b"|a|b|\n" * 50000, 13
        elif shape == "quotes":
            original, at = b"> " * 10000 + b"word", 20002
        elif shape == "brackets":
            original, at = b"[" * 10000 + b"word" + b"]" * 10000, 10002
        else:
            assert shape in ("single", "paragraphs")
        note.write_bytes(original)
        steps = Path(tmp) / "steps"
        window = "normal" if width == "900" else "full"
        scroll = "menu 50\nscroll-frames\n" if os.getenv("KEY_SCROLL") else ""
        # The lowest zoom is now 70%. Keep the 60-row workload on a laptop.
        profile = Path(tmp) / "settings"
        profile.mkdir()
        (profile / "config").write_text("writing-font-size=13\nwriting-line-height=1.72\n")
        zoom = "menu 21\n" * 2
        steps.write_text(
            f"open {note}\nmenu 51\n{zoom}life {window}\nlife {scale}\n"
            f"appearance {theme}\nframes {width} {at}\ncmd s\n{scroll}close\n"
        )
        env = dict(
            os.environ,
            SIMPLEMD_BLOOD_HOME=tmp + "/settings",
            SIMPLEMD_BLOOD_EDIT_ONLY=tmp,
        )
        result = subprocess.run(
            [exe, "--window-drive", steps],
            env=env,
            capture_output=True,
            text=True,
            timeout=14,
        )
        log = result.stderr
        (exe.parent / "keys.log").write_text(log)
        if result.returncode:
            print(log[-1200:])
            sys.exit(1)
        assert note.read_bytes() == original[:at] + b"a" * 40 + original[at:]
        marks = {
            int(record.split()[1]): list(map(float, record.split()[2:]))
            for record in log.splitlines()
            if record.startswith("mark ")
        }
        for group in range(4 if scroll else 3):
            rows = [
                list(map(int, record.split()[2:]))
                for record in log.splitlines()
                if record.startswith(f"frame {group} ")
            ]
            assert len(rows) == (120 if group == 3 else 40)
            a = 4 if group == 3 else group

            def cpu_seconds(i):
                return 60 * (marks[i + 1][-1] - marks[i][-1]) / (marks[i + 1][0] - marks[i][0])

            extras = [cpu_seconds(a), marks[a + 1][1]]
            if group == 3:
                extras += [sum(end > 1e9 / 120 for _, end, _ in rows), cpu_seconds(6)]
            stats = [
                (
                    statistics.median(col) / 1e6,
                    sorted(col)[len(rows) * 95 // 100 - 1] / 1e6,
                )
                for col in zip(*rows)
            ]
            with (exe.parent / "keys.txt").open("a") as out:
                print(
                    shape,
                    os.environ["KEY_CASE"],
                    env["SIMPLEMD_BLOOD_DRAW"],
                    os.getloadavg()[0],
                    group,
                    *stats,
                    *extras,
                    file=out,
                )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        assert os.environ["MAC_SLOT_HELD"]
        exe = root / "build" / os.getenv("KEY_BINARY", "keys")
        assert Path(sys.argv[1]) == exe and exe.parent == root / "build"
        run()
    else:
        assert os.environ["MAC_SLOT_HELD"]
        build()
        if os.getenv("KEY_BUILD_ONLY"):
            sys.exit(0)
        scale = os.getenv("KEY_SCALE", "2x")
        theme = os.getenv("KEY_THEME", "light")
        (exe.parent / "keys.txt").write_text("")
        for i, size in enumerate([10240, 10485760]):
            for j, width in enumerate([900, 1728]):
                for draw in ["cpu", "metal"] if i == j else ["metal", "cpu"]:
                    env = dict(
                        os.environ,
                        KEY_CASE=f"{size} {width} {scale} {theme}",
                        SIMPLEMD_BLOOD_DRAW=draw,
                    )
                    subprocess.run(
                        [root / "tools/proofs", exe, "../../pkg/paint/keys.py"],
                        env=env,
                        check=True,
                    )
