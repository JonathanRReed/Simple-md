"""Offline verification for the Step 1 Quick Look posix_spawn & fallback proof.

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

        # 3. spawn_probe.m compiles cleanly in both on-demand and early-spawn modes.
        for early in (0, 1):
            out = scratch / f"spawn_probe_{early}"
            run_cmd(
                "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
                "-target", "arm64-apple-macos13.0",
                "-fapplication-extension", "-e", "_NSExtensionMain",
                f"-DEARLY_SPAWN={early}",
                "-framework", "Foundation", "-framework", "AppKit", "-framework", "QuickLookUI",
                str(HERE / "spawn_probe.m"), "-o", str(out),
            )
            out.unlink()

        # 4. fallback_probe.m compiles cleanly (object compile check).
        fb_obj = scratch / "fallback_probe.o"
        run_cmd(
            "xcrun", "clang", "-c", "-Oz", "-fobjc-arc", "-Wall", "-Werror",
            "-target", "arm64-apple-macos13.0",
            "-fapplication-extension",
            str(HERE / "fallback_probe.m"), "-o", str(fb_obj),
        )
        fb_obj.unlink()

        # 5. Summary, note heading, and reply parsing logic checks.
        note = run_bench.make_probe_note("CEDAR", "BEACON", 3)
        assert note.startswith("# CEDAR BEACON NOTE 03\n")
        parsed = run_bench.parse_probe_reply("OK bytes=1582 file_err=1 net_err=1")
        assert parsed == {"ok": True, "bytes": 1582, "file_err": 1, "net_err": 1}

        logs = [
            {"mode": "cold_purged", "file": "cold-purged-01.qlprobe", "spawn_rc": 0, "exit_code": 0,
             "reply": "OK bytes=10", "pid": 100, "early_used": False, "spawn_to_first_byte_ms": 42.0,
             "write_to_first_byte_ms": 19.0, "prepare_to_first_byte_ms": 43.0, "early_lead_ms": 0.0,
             "ext_load_to_prepare_ms": 12.0, "read_file_ms": 1.0, "total_ms": 44.0},
            {"mode": "fb_cold_purged", "file": "fb-cold-purged-01.qlfb", "spawn_rc": 0, "exit_code": 0,
             "reply": "OK bytes=10 tokens=5", "pid": 200, "parse_ms": 1.5,
             "ext_load_to_prepare_ms": 14.0, "read_file_ms": 1.0, "total_ms": 3.0},
        ]
        fpress = [
            {"mode": "cold_purged", "file": "cold-purged-01.qlprobe", "outcome": "ok", "word_ms": 310.0, "panel_ms": 180.0},
            {"mode": "fb_cold_purged", "file": "fb-cold-purged-01.qlfb", "outcome": "ok", "word_ms": 220.0, "panel_ms": 170.0},
        ]
        s = run_bench.summarize_probe(logs, fpress)
        assert s["cold_purged"]["spawn_to_first_byte_ms"]["median"] == 42.0
        assert s["cold_purged"]["rest_ms"]["median"] == 268.0
        assert s["fb_cold_purged"]["parse_ms"]["median"] == 1.5
        assert s["fb_cold_purged"]["rest_ms"]["median"] == 218.5
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print("ALL STEP-1 SPAWN & FALLBACK PROOF CHECKS PASSED")


if __name__ == "__main__":
    main()
