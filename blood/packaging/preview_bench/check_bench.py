"""Offline verification for the Step 3 Finder preview benchmark harness.

Safe to run on any Mac: NEVER creates .app or .appex bundles, NEVER calls
pluginkit/qlmanage/lsregister, and NEVER opens a window.
"""

import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_bench
import variants


def run_cmd(*args: str, env=None, check: bool = True) -> sp.CompletedProcess:
    proc = sp.run(list(args), capture_output=True, text=True, env=env, errors="replace")
    if check and proc.returncode != 0:
        raise AssertionError(
            f"Command failed ({proc.returncode}): {' '.join(args)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def main() -> None:
    scratch = HERE.parents[1] / "build/preview-bench-check"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    clean_env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "RUNNER_ENVIRONMENT")}
    try:
        # 1. run_bench.py refuses outside GitHub-hosted runners.
        proc = run_cmd(sys.executable, "-B", str(HERE / "run_bench.py"), "--out", str(scratch / "out"),
                       env=clean_env, check=False)
        assert proc.returncode != 0, "run_bench.py did not refuse outside GitHub"

        # 2. ql_press.m compiles with -Wall -Werror and refuses outside GitHub.
        ql_press = scratch / "ql_press_check"
        run_cmd(
            "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
            "-mmacosx-version-min=15.0",
            "-framework", "Cocoa",
            "-framework", "CoreMedia",
            "-framework", "CoreVideo",
            "-framework", "QuartzCore",
            "-framework", "ScreenCaptureKit",
            "-framework", "UniformTypeIdentifiers",
            "-framework", "Vision",
            str(HERE / "ql_press.m"), "-o", str(ql_press),
        )
        assert run_cmd(str(ql_press), "--check", env=clean_env, check=False).returncode == 2
        ql_press.unlink()

        # 3. ql_thumb.m compiles with -Wall -Werror and refuses outside GitHub.
        ql_thumb = scratch / "ql_thumb_check"
        run_cmd(
            "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
            "-mmacosx-version-min=15.0",
            "-framework", "Cocoa",
            "-framework", "QuickLookThumbnailing",
            str(HERE / "ql_thumb.m"), "-o", str(ql_thumb),
        )
        assert run_cmd(str(ql_thumb), "/tmp/nope", env=clean_env, check=False).returncode == 2
        ql_thumb.unlink()

        # 4. Notes & summary logic check.
        assert len(variants.make_note_1582("Alpha").encode("utf-8")) == 1582
        big = run_bench.make_5mb_note("Alpha")
        assert len(big.encode("utf-8")) >= 5_000_000 and "Plant Diary" in big and "stone pier" in big

        presses = [
            {"key": "ours-small", "press": 1, "outcome": "ok", "word_ms": 310.0, "panel_ms": 260.0},
            {"key": "ours-small", "press": 2, "outcome": "ok", "word_ms": 165.0, "panel_ms": 140.0},
        ]
        s = run_bench.summarize(presses, ["ours-small"])
        assert s["ours-small"]["p1"]["word_ms"]["median"] == 310.0
        assert s["ours-small"]["p2"]["word_ms"]["median"] == 165.0
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print("ALL STEP-3 BENCH CHECKS PASSED")


if __name__ == "__main__":
    main()
