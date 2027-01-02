"""Offline verification for the Step 2 Finder preview & purge comparison bench.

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
        proc = run_cmd(
            sys.executable, "-B", str(HERE / "run_bench.py"), "--out", str(scratch / "out"),
            env=clean_env, check=False,
        )
        assert proc.returncode != 0, "run_bench.py did not refuse outside GitHub"

        # 2. ql_press.m compiles with -Wall -Werror and refuses outside GitHub.
        ql_press = scratch / "ql_press_check"
        run_cmd(
            "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
            "-mmacosx-version-min=15.0",
            "-framework", "Cocoa", "-framework", "CoreMedia", "-framework", "CoreVideo",
            "-framework", "QuartzCore", "-framework", "ScreenCaptureKit",
            "-framework", "UniformTypeIdentifiers", "-framework", "Vision",
            str(HERE / "ql_press.m"), "-o", str(ql_press),
        )
        assert run_cmd(str(ql_press), "--check", env=clean_env, check=False).returncode == 2
        ql_press.unlink()

        # 3. ql_thumb.m compiles with -Wall -Werror and refuses outside GitHub.
        ql_thumb = scratch / "ql_thumb_check"
        run_cmd(
            "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
            "-mmacosx-version-min=15.0",
            "-framework", "Cocoa", "-framework", "QuickLookThumbnailing",
            str(HERE / "ql_thumb.m"), "-o", str(ql_thumb),
        )
        assert run_cmd(str(ql_thumb), "/tmp/nope", env=clean_env, check=False).returncode == 2
        ql_thumb.unlink()

        # 4. empty_ext.m compiles cleanly in both EmptyView (0) and EmptyRTF (1) modes.
        for mode in (0, 1):
            out = scratch / f"empty_ext_{mode}"
            run_cmd(
                "xcrun", "clang", "-Oz", "-fobjc-arc", "-Wall", "-Werror",
                "-target", "arm64-apple-macos15.0",
                "-fapplication-extension", "-e", "_NSExtensionMain",
                f"-DEMPTY_MODE={mode}",
                "-framework", "Foundation", "-framework", "AppKit",
                "-framework", "QuickLookUI", "-framework", "UniformTypeIdentifiers",
                str(HERE / "empty_ext.m"), "-o", str(out),
            )
            out.unlink()

        # 5. Note generators & summary aggregation checks.
        n = run_bench.make_note("CEDAR", "BEACON", 2)
        assert n.startswith("# CEDAR BEACON NOTE 02\n")
        big = run_bench.make_5mb_note("MAPLE", "HARBOR", 1)
        assert len(big.encode("utf-8")) >= 5_000_000 and big.startswith("# MAPLE HARBOR DIARY 01\n")

        s = run_bench.summarize([
            {"case": "ours_small_purged", "outcome": "ok", "word_ms": 1400.0, "panel_ms": 900.0},
            {"case": "empty_rtf_purged", "outcome": "ok", "word_ms": 600.0, "panel_ms": 400.0},
        ])
        assert s["ours_small_purged"]["word_ms"]["median"] == 1400.0
        assert s["empty_rtf_purged"]["word_ms"]["median"] == 600.0
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print("ALL STEP-2 BENCH CHECKS PASSED")


if __name__ == "__main__":
    main()
