"""Measure the fallback binary/extension size when linking ONLY pkg/markdown
and what it uses (text + html), using the real FallbackProbeController Obj-C
extension source (fallback_probe.m).

Safe to run locally: NEVER creates .app or .appex bundles unless --dmg-app is
explicitly passed on a GitHub-hosted runner.
"""

import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import zipfile
from typing import Any, Dict, Optional

HERE = Path(__file__).resolve().parent
BLOOD_DIR = HERE.parents[1]


def run(*args: Any, cwd: Optional[Path] = None, env: Optional[Dict[str, str]] = None, check: bool = True) -> sp.CompletedProcess:
    proc = sp.run(
        [str(a) for a in args],
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(map(str, args))}\n"
            f"STDOUT:\n{proc.stdout[-1500:]}\nSTDERR:\n{proc.stderr[-1500:]}"
        )
    return proc


def file_sizes(path: Path, scratch: Path) -> Dict[str, int]:
    raw = path.stat().st_size
    data = path.read_bytes()
    gz = len(gzip.compress(data, compresslevel=9))
    zpath = scratch / f"{path.name}.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(path, arcname=path.name)
    zbytes = zpath.stat().st_size
    zpath.unlink(missing_ok=True)
    return {"installed_bytes": raw, "zip_bytes": zbytes, "gzip_bytes": gz}


def measure_fallback(
    scratch: Path,
    dmg_app: Optional[Path] = None,
    export_appex_bin: Optional[Path] = None,
) -> Dict[str, Any]:
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)

    # Mirror ONLY text, markdown, and fallback_probe into a tiny workspace.
    ws = scratch / "ws"
    ws.mkdir()
    for p in ("text", "markdown"):
        run(
            "/usr/bin/rsync", "-a", "--delete",
            "--exclude", "build", "--exclude", "workspace.blood",
            "--exclude", "package.lock", "--exclude", "k2*", "--exclude", "bench",
            f"{BLOOD_DIR}/pkg/{p}/", f"{ws}/{p}/",
        )
    shutil.copytree(HERE / "fallback_probe", ws / "fallback_probe")
    (ws / "workspace.blood").write_text(
        'Workspace { members: ["text", "markdown", "fallback_probe"] }\n',
        encoding="utf-8",
    )
    shutil.copy2(BLOOD_DIR / "pkg/markdown/alone.lock", ws / "package.lock")

    bloodw = BLOOD_DIR / "bloodw"
    results: Dict[str, Any] = {}

    # 1. Standalone exe (--release and --release --opt z)
    for tag, extra in (("exe_release", ["--release"]), ("exe_opt_z", ["--release", "--opt", "z", "--lto", "full"])):
        out_bin = scratch / f"fallback_{tag}"
        run(bloodw, "build", "fallback_probe.main", *extra, "-o", out_bin, cwd=ws)
        unstripped = out_bin.stat().st_size
        run("strip", "-x", out_bin, check=False)
        info = file_sizes(out_bin, scratch)
        info["unstripped_bytes"] = unstripped
        smoke = sp.run([str(out_bin)], input="# Hello\n\n**bold** [link](https://example.com)\n", text=True, capture_output=True)
        info["smoke_rc"] = smoke.returncode
        info["smoke_out"] = smoke.stdout.strip()
        results[tag] = info

    # 2. Staticlib (--release --opt z) linked into the real Obj-C FallbackProbeController Mach-O.
    static_lib = scratch / "libfallback.a"
    hdr = scratch / "fallback.h"
    build_static = run(
        bloodw, "build", "fallback_probe.main",
        "--emit", "staticlib", "--release", "--opt", "z", "--lto", "full",
        "--emit-header", hdr, "-o", static_lib,
        cwd=ws, check=False,
    )
    if build_static.returncode == 0 and static_lib.exists():
        results["staticlib_opt_z"] = file_sizes(static_lib, scratch)
        appex_bin = scratch / "FallbackProbe_macho"
        link = run(
            "xcrun", "clang", "-Oz", "-fobjc-arc", "-Wall", "-Werror",
            "-target", "arm64-apple-macos13.0",
            "-fapplication-extension", "-e", "_NSExtensionMain",
            "-Wl,-dead_strip",
            "-framework", "Foundation", "-framework", "AppKit", "-framework", "QuickLookUI",
            HERE / "fallback_probe.m", static_lib, "-o", appex_bin,
            check=False,
        )
        if link.returncode == 0 and appex_bin.exists():
            unstripped = appex_bin.stat().st_size
            run("strip", "-x", appex_bin, check=False)
            info = file_sizes(appex_bin, scratch)
            info["unstripped_bytes"] = unstripped
            results["appex_with_markdown_opt_z"] = info
            if export_appex_bin is not None:
                export_appex_bin.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(appex_bin, export_appex_bin)
        else:
            results["appex_with_markdown_opt_z"] = {
                "error": "link_failed",
                "stderr": link.stderr[-1200:],
            }
    else:
        results["staticlib_opt_z"] = {
            "error": "build_failed",
            "stderr": build_static.stderr[-1200:],
        }

    # 3. Optional ULMO .dmg delta on GitHub-hosted runner only.
    if dmg_app is not None:
        if not (sys.platform == "darwin" and os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"):
            raise SystemExit("--dmg-app is only permitted on GitHub-hosted macOS runners.")
        appex_bin = scratch / "FallbackProbe_macho"
        if appex_bin.exists():
            def make_dmg(src_app: Path, tag: str) -> Dict[str, int]:
                img = scratch / f"dmg-{tag}-dir"
                dmg = scratch / f"dmg-{tag}.dmg"
                zp = scratch / f"dmg-{tag}.zip"
                shutil.rmtree(img, ignore_errors=True)
                dmg.unlink(missing_ok=True)
                zp.unlink(missing_ok=True)
                img.mkdir(parents=True)
                run("ditto", "-c", "-k", "--keepParent", src_app, zp)
                run("ditto", src_app, img / "SimpleMD.app")
                os.symlink("/Applications", img / "Applications")
                run("hdiutil", "create", "-srcfolder", img, "-volname", "SimpleMD", "-fs", "HFS+", "-format", "ULMO", dmg)
                installed = sum(f.stat().st_size for f in src_app.rglob("*") if f.is_file() and not f.is_symlink())
                out = {"installed_bytes": installed, "zip_bytes": zp.stat().st_size, "dmg_bytes": dmg.stat().st_size}
                shutil.rmtree(img, ignore_errors=True)
                dmg.unlink(missing_ok=True)
                zp.unlink(missing_ok=True)
                return out

            before = make_dmg(dmg_app, "before")
            copy_app = scratch / "SimpleMD-fallback.app"
            run("ditto", dmg_app, copy_app)
            plug = copy_app / "Contents/PlugIns/FallbackProbe.appex/Contents"
            (plug / "MacOS").mkdir(parents=True)
            shutil.copy2(appex_bin, plug / "MacOS/FallbackProbe")
            shutil.copy2(BLOOD_DIR / "app/native/preview/Info.plist", plug / "Info.plist")
            after = make_dmg(copy_app, "after")
            results["dmg_delta"] = {
                "before": before,
                "after": after,
                "delta": {
                    "installed_bytes": after["installed_bytes"] - before["installed_bytes"],
                    "zip_bytes": after["zip_bytes"] - before["zip_bytes"],
                    "dmg_bytes": after["dmg_bytes"] - before["dmg_bytes"],
                },
            }
            shutil.rmtree(copy_app, ignore_errors=True)

    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scratch", type=Path, default=BLOOD_DIR / "build/fallback-size-check")
    parser.add_argument("--dmg-app", type=Path, default=None)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()
    try:
        res = measure_fallback(args.scratch.resolve(), dmg_app=args.dmg_app.resolve() if args.dmg_app else None)
        print(json.dumps(res, indent=2))
    finally:
        if not args.keep:
            shutil.rmtree(args.scratch, ignore_errors=True)


if __name__ == "__main__":
    main()
