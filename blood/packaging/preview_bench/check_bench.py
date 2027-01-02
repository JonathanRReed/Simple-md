"""Offline verification for the Finder preview benchmark harness.

Safe to run on any Mac: NEVER creates .app or .appex bundles, NEVER calls
pluginkit/qlmanage/lsregister, and NEVER opens a window.
"""

import os
from pathlib import Path
import plistlib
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


def check_safety_gates(scratch: Path) -> None:
    # 1. run_bench.py must refuse outside GitHub-hosted runners.
    clean_env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "RUNNER_ENVIRONMENT")}
    proc = run_cmd(sys.executable, "-B", str(HERE / "run_bench.py"), "--out", str(scratch / "out"),
                   env=clean_env, check=False)
    assert proc.returncode != 0, "run_bench.py did not refuse outside GitHub"

    # 2. ql_press.m must compile cleanly and refuse outside GitHub-hosted runners.
    ql_bin = scratch / "ql_press_check"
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
        str(HERE / "ql_press.m"),
        "-o", str(ql_bin),
    )
    proc = run_cmd(str(ql_bin), "--check", env=clean_env, check=False)
    assert proc.returncode == 2, f"ql_press did not refuse outside GitHub: rc={proc.returncode}"
    ql_bin.unlink()
    print("Safety gates + ql_press.m compilation: OK")


def check_sources_and_plists(scratch: Path) -> None:
    # Validate note sizes, placeholder safety, RTF validity, and plists.
    for label in ("Alpha", "Bravo"):
        note = variants.make_note_1582(label)
        assert len(note.encode("utf-8")) == 1582
        assert "Harbor Beacon Notes" in note and "stone pier" in note

    for v in variants.OBJC_VARIANTS + variants.SWIFT_VARIANTS:
        ph = variants.make_placeholder_1582(v.key, "a")
        assert len(ph.encode("utf-8")) == 1582
        assert "Harbor" not in ph and "stone pier" not in ph
        pl = plistlib.loads(variants.extension_info_plist(v))
        ext = pl["NSExtension"]
        assert ext["NSExtensionPointIdentifier"] == "com.apple.quicklook.preview"
        assert ext["NSExtensionPrincipalClass"] == v.principal
        attrs = ext["NSExtensionAttributes"]
        assert attrs["QLSupportedContentTypes"] == [v.uti]
        if v.api == "view":
            assert "QLIsDataBasedPreview" not in attrs
        else:
            assert attrs["QLIsDataBasedPreview"] is True

    host_pl = plistlib.loads(variants.host_info_plist(variants.OBJC_VARIANTS + variants.SWIFT_VARIANTS))
    assert len(host_pl["UTExportedTypeDeclarations"]) == 14
    for decl in host_pl["UTExportedTypeDeclarations"]:
        assert decl["UTTypeConformsTo"] == ["public.data"]

    # Validate generated RTF parses cleanly with textutil.
    rtf_file = scratch / "sample.rtf"
    rtf_file.write_text(variants.fixed_rtf("objc-rtf"), encoding="utf-8")
    plain = run_cmd("textutil", "-convert", "txt", "-stdout", str(rtf_file)).stdout
    assert "Harbor Beacon Notes" in plain and "stone pier" in plain and "objc-rtf" in plain
    rtf_file.unlink()

    # Compile-check all 7 Objective-C extensions (plain Mach-O, NOT bundles) and check linked libs.
    for v in variants.OBJC_VARIANTS:
        src = scratch / f"{v.exec_name}.m"
        exe = scratch / f"bin_{v.exec_name}"
        src.write_text(variants.objc_source(v), encoding="utf-8")
        cmd = [
            "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
            "-target", "arm64-apple-macos13.0",
            "-fapplication-extension",
            "-e", "_NSExtensionMain",
        ]
        for fw in variants.objc_frameworks(v):
            cmd += ["-framework", fw]
        cmd += [str(src), "-o", str(exe)]
        run_cmd(*cmd)
        libs = run_cmd("otool", "-L", str(exe)).stdout
        assert "libswift" not in libs, f"{v.key} unexpectedly links Swift"
        if v.api != "view":
            assert "AppKit.framework" not in libs, f"{v.key} unexpectedly links AppKit"
        if v.api != "pdf-doc":
            assert "PDFKit.framework" not in libs, f"{v.key} unexpectedly links PDFKit"
        exe.unlink()
        src.unlink()
    print("All 7 Objective-C extensions compile + link cleanly: OK")

    # Compile-check all 7 Swift extensions (plain Mach-O, NOT bundles).
    swift_cache = scratch / "swift-cache"
    swift_cache.mkdir(exist_ok=True)
    for v in variants.SWIFT_VARIANTS:
        src = scratch / f"{v.exec_name}.swift"
        exe = scratch / f"bin_{v.exec_name}"
        src.write_text(variants.swift_source(v), encoding="utf-8")
        run_cmd(
            "xcrun", "swiftc", "-O",
            "-target", "arm64-apple-macos13.0",
            "-module-cache-path", str(swift_cache),
            "-parse-as-library",
            "-application-extension",
            "-module-name", v.exec_name,
            "-Xlinker", "-e", "-Xlinker", "_NSExtensionMain",
            str(src), "-o", str(exe),
        )
        exe.unlink()
        src.unlink()
    print("All 7 Swift extensions compile + link cleanly: OK")


def check_log_split_and_summary() -> None:
    presses = [
        {"round": 1, "variant": "objc-pdf-data", "press": 1, "outcome": "ok", "t0_uptime_ms": 10000.0,
         "word_ms": 210.0, "panel_ms": 40.0, "capture_ms": 2800, "tag_matched": True},
        {"round": 1, "variant": "objc-pdf-data", "press": 2, "outcome": "ok", "t0_uptime_ms": 14000.0,
         "word_ms": 95.0, "panel_ms": 30.0, "capture_ms": 2800, "tag_matched": True},
        {"round": 1, "variant": "old-0.5.0", "press": 1, "outcome": "ok", "t0_uptime_ms": 20000.0,
         "word_ms": 1100.0, "panel_ms": 45.0, "capture_ms": 4800},
    ]
    # Assume mach_numer=125, mach_denom=3 (Apple Silicon 24MHz -> 125/3 ns/tick).
    numer, denom = 125, 3
    to_mach = lambda ms: int(round(ms * 1e6 * denom / numer))
    events = [
        {"machTimestamp": to_mach(10000.0), "subsystem": "com.jonathanrreed.qlbench", "category": "harness",
         "process": "ql_press", "eventMessage": "bench_press variant=objc-pdf-data press=1 t0_ms=10000.000"},
        {"machTimestamp": to_mach(10080.0), "subsystem": "com.jonathanrreed.qlbench", "category": "objc-pdf-data",
         "process": "BenchObjcPDFData", "eventMessage": "bench_ctor pid=4200 variant=objc-pdf-data uptime_ms=10080.000"},
        {"machTimestamp": to_mach(10105.0), "subsystem": "com.jonathanrreed.qlbench", "category": "objc-pdf-data",
         "process": "BenchObjcPDFData", "eventMessage": "bench_init pid=4200 variant=objc-pdf-data uptime_ms=10105.000 since_ctor_ms=25.000"},
        {"machTimestamp": to_mach(10120.0), "subsystem": "com.jonathanrreed.qlbench", "category": "objc-pdf-data",
         "process": "BenchObjcPDFData", "eventMessage": "bench_req pid=4200 variant=objc-pdf-data uptime_ms=10120.000"},
        {"machTimestamp": to_mach(10128.0), "subsystem": "com.jonathanrreed.qlbench", "category": "objc-pdf-data",
         "process": "BenchObjcPDFData", "eventMessage": "bench_block_done pid=4200 variant=objc-pdf-data start_ms=10123.000 uptime_ms=10128.000 draw_ms=5.000 bytes=2048"},
        {"machTimestamp": to_mach(14000.0), "subsystem": "com.jonathanrreed.qlbench", "category": "harness",
         "process": "ql_press", "eventMessage": "bench_press variant=objc-pdf-data press=2 t0_ms=14000.000"},
        {"machTimestamp": to_mach(14022.0), "subsystem": "com.jonathanrreed.qlbench", "category": "objc-pdf-data",
         "process": "BenchObjcPDFData", "eventMessage": "bench_req pid=4200 variant=objc-pdf-data uptime_ms=14022.000"},
        {"machTimestamp": to_mach(14026.0), "subsystem": "com.jonathanrreed.qlbench", "category": "objc-pdf-data",
         "process": "BenchObjcPDFData", "eventMessage": "bench_block_done pid=4200 variant=objc-pdf-data start_ms=14023.000 uptime_ms=14026.000 draw_ms=3.000 bytes=2048"},
        {"machTimestamp": to_mach(20300.0), "subsystem": "com.jonathanreed.simplemd.quicklook", "category": "preview",
         "process": "SimpleMDQLPreview", "eventMessage": "Provider initialized pid=5100 uptime=20.3"},
        {"machTimestamp": to_mach(20310.0), "subsystem": "com.jonathanreed.simplemd.quicklook", "category": "preview",
         "process": "SimpleMDQLPreview", "eventMessage": "Preview preparing file=<private> pid=5100"},
        {"machTimestamp": to_mach(20490.0), "subsystem": "com.jonathanreed.simplemd.quicklook", "category": "preview",
         "process": "SimpleMDQLPreview", "eventMessage": "Renderer initialized context_ms=15.0 bundle_read_ms=5.0 bundle_eval_ms=160.0 bundle_bytes=100000"},
        {"machTimestamp": to_mach(20520.0), "subsystem": "com.jonathanreed.simplemd.quicklook", "category": "preview",
         "process": "SimpleMDQLPreview", "eventMessage": "Renderer rendered render_ms=30.0 images_ms=0.0 images_requested=0 images_embedded=0"},
        {"machTimestamp": to_mach(20525.0), "subsystem": "com.jonathanreed.simplemd.quicklook", "category": "preview",
         "process": "SimpleMDQLPreview", "eventMessage": "Preview ready file=<private> read_bytes=1582 truncated=false invalid_utf8=false html_bytes=4096 elapsed_ms=215.0"},
    ]
    run_bench.attach_log_splits(presses, events, numer, denom)

    s0 = presses[0]["log_split"]
    assert abs(s0["ctor_ms"] - 80.0) < 0.1
    assert abs(s0["draw_ms"] - 5.0) < 0.1
    assert abs(s0["after_reply_ms"] - 82.0) < 0.1
    s2 = presses[2]["log_split"]
    assert abs(s2["old_renderer_init_ms"] - 180.0) < 0.1
    assert abs(s2["draw_ms"] - 30.0) < 0.1
    assert abs(s2["after_reply_ms"] - 575.0) < 0.5

    summary = run_bench.summarize_phase(presses, ["objc-pdf-data", "old-0.5.0"])
    assert summary["objc-pdf-data"]["p1"]["word_ms"]["median"] == 210.0
    assert summary["objc-pdf-data"]["p2"]["word_ms"]["median"] == 95.0
    print("Log alignment + summary math: OK")


def main() -> None:
    scratch = HERE.parents[1] / "build/preview-bench-check"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    try:
        check_safety_gates(scratch)
        check_sources_and_plists(scratch)
        check_log_split_and_summary()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print("ALL PREVIEW BENCH CHECKS PASSED")


if __name__ == "__main__":
    main()
