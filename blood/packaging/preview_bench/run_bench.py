"""Step 2 GitHub-hosted Finder preview & thumbnail proof benchmark.

Refuses to run anywhere outside GitHub-hosted macOS runners.
Measures on both Macs:
  1. Real SimpleMD.app size before and after `./app/build-app --with-extensions`
     (installed, .zip, and real hdiutil ULMO .dmg delta next to the +150 KB
     budget and run-2 baseline).
  2. Machine quiet wait + 3/3 plain .txt OCR self-test (stops immediately with
     pictures if any fails).
  3. Post-`sudo purge` speed comparison (10 starts each + very first start apart
     + unpurged cold + warm) to separate macOS overhead from ours:
       - Apple's built-in `.txt` preview
       - `EmptyView.appex` (minimal view extension, no Blood/Markdown)
       - `EmptyRTF.appex` (`QLIsDataBasedPreview` with UTTypeRTF, no HTML/web view)
       - Ours: `BloodPreview.appex` sharing `Contents/Frameworks/libBloodPreview.dylib`
         (small note, long AGENTS.md, and 5 MB note)
  4. Light & Dark Finder screenshots of Showcase.md, small.md, AGENTS.md (next to
     app Read view `--headless-render`) AND Showcase.qlrtf (data-based RTF look),
     verifying scroll-to-top, inline-code pill height, and horizontal-only table borders.
  5. `BloodThumbnail.appex` (pure Obj-C sharing `libBloodPreview.dylib`) cold & warm
     timings and thumbnail PNGs.
Writes raw.json, summary.json, and summary.md after every phase so nothing is lost.
"""

import argparse
import json
import os
from pathlib import Path
import plistlib
import shutil
import statistics
import subprocess as sp
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

LSREGISTER = (
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/"
    "LaunchServices.framework/Support/lsregister"
)
OURS_ID = "com.jonathanrreed.simplemd-blood.preview"
OURS_THUMB_ID = "com.jonathanrreed.simplemd-blood.thumbnail"
EMPTY_VIEW_ID = "com.jonathanrreed.simplemd-blood.emptyview"
EMPTY_RTF_ID = "com.jonathanrreed.simplemd-blood.emptyrtf"
EMPTY_VIEW_UTI = "com.jonathanrreed.simplemd-blood.qlview"
EMPTY_RTF_UTI = "com.jonathanrreed.simplemd-blood.qlrtf"

HEADING_WORDS = [
    ("CEDAR", "BEACON"),
    ("MAPLE", "HARBOR"),
    ("ALDER", "RIDGE"),
    ("BIRCH", "ANCHOR"),
    ("SPRUCE", "LANTERN"),
    ("WILLOW", "SUMMIT"),
    ("ROWAN", "BREAKWATER"),
    ("LINDEN", "COMPASS"),
    ("ASPEN", "HEADLAND"),
    ("HAWTHORN", "FERRY"),
    ("JUNIPER", "SEAWALL"),
    ("POPLAR", "CHANNEL"),
]

SHOWCASE_MD = """# Ferry to Birch Island

The boat leaves **North Pier** at eight with `blood/` and `~/Downloads/Simple-md`. Read the [timetable](https://example.invalid/times) before boarding.

| Stop | Leaves | Returns |
| --- | ---: | ---: |
| North Pier | 18:30 | 20:10 |
| Birch Island | 18:55 | 19:45 |

> Keep a dry spare lamp in the boathouse locker whenever fog rolls in.

```python
def tickets(people):
    return people * 2  # there and back
```

- [x] Buy tickets
- [ ] Pack lunch

![Harbour Chart](https://example.invalid/chart.png)
"""


def is_hosted_github_mac() -> bool:
    return (
        sys.platform == "darwin"
        and os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
    )


def require_hosted_mac() -> None:
    if not is_hosted_github_mac():
        raise SystemExit("run_bench.py refuses to run outside GitHub-hosted macOS runners.")


def run(
    *args: Any,
    check: bool = True,
    timeout: int = 180,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
) -> sp.CompletedProcess:
    proc = sp.run(
        [str(a) for a in args],
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=str(cwd) if cwd else None,
        env=env,
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(map(str, args))}\n"
            f"STDOUT: {proc.stdout[-800:]}\nSTDERR: {proc.stderr[-800:]}"
        )
    return proc


def pgrep_exact(name: str) -> List[int]:
    proc = run("pgrep", "-x", name, check=False, timeout=10)
    if proc.returncode != 0:
        return []
    return [int(line.strip()) for line in proc.stdout.splitlines() if line.strip().isdigit()]


def kill_and_wait(name: str, timeout: float = 4.0) -> None:
    run("pkill", "-9", "-x", name, check=False, timeout=10)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not pgrep_exact(name):
            return
        time.sleep(0.05)


def purge_disk_cache() -> Tuple[bool, float]:
    t0 = time.monotonic()
    proc = run("sudo", "-n", "purge", check=False, timeout=45)
    return proc.returncode == 0, round((time.monotonic() - t0) * 1000.0, 1)


def wait_until_quiet(max_wait_s: float = 90.0, target_load: float = 5.0) -> Dict[str, Any]:
    t0 = time.monotonic()
    start_load = round(os.getloadavg()[0], 2)
    cur = start_load
    while cur > target_load and (time.monotonic() - t0) < max_wait_s:
        print(f"  Waiting for quiet machine (load_avg={cur:.2f} > {target_load})...", flush=True)
        time.sleep(3.0)
        cur = round(os.getloadavg()[0], 2)
    waited = round(time.monotonic() - t0, 1)
    print(f"  Machine ready: load_avg {start_load:.2f} -> {cur:.2f} (waited {waited:.1f}s)", flush=True)
    return {"start_load": start_load, "end_load": cur, "waited_s": waited}


def dir_bytes(path: Path) -> int:
    total = 0
    for f in path.rglob("*"):
        if f.is_file() and not f.is_symlink():
            total += f.stat().st_size
    return total


def package_sizes(app_path: Path, scratch: Path, tag: str) -> Dict[str, Any]:
    installed = dir_bytes(app_path)
    zip_path = scratch / f"{tag}.zip"
    dmg_path = scratch / f"{tag}.dmg"
    img_dir = scratch / f"{tag}-img"
    for p in (zip_path, dmg_path):
        p.unlink(missing_ok=True)
    if img_dir.exists():
        shutil.rmtree(img_dir)
    img_dir.mkdir(parents=True)
    run("ditto", "-c", "-k", "--keepParent", app_path, zip_path, timeout=120)
    run("ditto", app_path, img_dir / "SimpleMD.app", timeout=120)
    os.symlink("/Applications", img_dir / "Applications")
    run(
        "hdiutil", "create", "-srcfolder", img_dir,
        "-volname", "SimpleMD", "-fs", "HFS+", "-format", "ULMO", dmg_path,
        timeout=180,
    )
    res: Dict[str, Any] = {
        "installed_bytes": installed,
        "zip_bytes": zip_path.stat().st_size,
        "dmg_bytes": dmg_path.stat().st_size,
    }
    lib = app_path / "Contents/Frameworks/libBloodPreview.dylib"
    if lib.exists():
        res["dylib_bytes"] = lib.stat().st_size
    plugins = app_path / "Contents/PlugIns"
    if plugins.exists():
        pb = plugins / "BloodPreview.appex/Contents/MacOS/BloodPreview"
        tb = plugins / "BloodThumbnail.appex/Contents/MacOS/BloodThumbnail"
        if pb.exists():
            res["preview_bin_bytes"] = pb.stat().st_size
        if tb.exists():
            res["thumbnail_bin_bytes"] = tb.stat().st_size
        res["plugins_bytes"] = dir_bytes(plugins)
    shutil.rmtree(img_dir, ignore_errors=True)
    zip_path.unlink(missing_ok=True)
    dmg_path.unlink(missing_ok=True)
    return res


def compile_helpers(src_dir: Path, temp_dir: Path) -> Tuple[Path, Path]:
    ql_press = temp_dir / "ql_press"
    run(
        "xcrun", "clang", "-O2", "-fobjc-arc", "-mmacosx-version-min=15.0",
        "-framework", "Cocoa",
        "-framework", "CoreMedia",
        "-framework", "CoreVideo",
        "-framework", "QuartzCore",
        "-framework", "ScreenCaptureKit",
        "-framework", "UniformTypeIdentifiers",
        "-framework", "Vision",
        src_dir / "ql_press.m", "-o", ql_press,
        timeout=120,
    )
    ql_thumb = temp_dir / "ql_thumb"
    run(
        "xcrun", "clang", "-O2", "-fobjc-arc", "-mmacosx-version-min=15.0",
        "-framework", "Cocoa",
        "-framework", "QuickLookThumbnailing",
        src_dir / "ql_thumb.m", "-o", ql_thumb,
        timeout=120,
    )
    return ql_press, ql_thumb


def build_and_install_apps(blood_dir: Path, src_dir: Path, temp_dir: Path) -> Dict[str, Any]:
    env = dict(os.environ, MAC_SLOT_HELD="ci")
    print("Building SimpleMD.app WITHOUT extensions (size baseline)...", flush=True)
    run("./app/build-app", cwd=blood_dir, env=env, timeout=300)
    app = blood_dir / "build/SimpleMD.app"
    before = package_sizes(app, temp_dir, "before")
    print("Size BEFORE extensions:", json.dumps(before), flush=True)

    print("Building SimpleMD.app --with-extensions (shared dylib + Preview + Thumbnail)...", flush=True)
    run("./app/build-app", "--with-extensions", cwd=blood_dir, env=env, timeout=300)
    after = package_sizes(app, temp_dir, "after")
    print("Size AFTER extensions:", json.dumps(after), flush=True)

    dest = Path("/Applications/SimpleMD.app")
    if dest.exists():
        shutil.rmtree(dest)
    run("ditto", app, dest, timeout=120)
    run(LSREGISTER, "-f", dest, timeout=60)
    run("pluginkit", "-a", dest / "Contents/PlugIns/BloodPreview.appex", timeout=30)
    run("pluginkit", "-a", dest / "Contents/PlugIns/BloodThumbnail.appex", timeout=30)
    run("pluginkit", "-e", "use", "-i", OURS_ID, timeout=30)
    run("pluginkit", "-e", "use", "-i", OURS_THUMB_ID, timeout=30)

    # Separate tiny host app for EmptyView.appex & EmptyRTF.appex (never touches SimpleMD.app sizes!).
    empty_app = Path("/Applications/SimpleMDProbeEmpty.app")
    if empty_app.exists():
        shutil.rmtree(empty_app)
    (empty_app / "Contents/MacOS").mkdir(parents=True)
    (empty_app / "Contents/PlugIns").mkdir(parents=True)
    # Tiny valid Mach-O host executable for the probe app.
    stub_c = temp_dir / "stub_main.c"
    stub_c.write_text("int main(void) { return 0; }\n", encoding="utf-8")
    run("xcrun", "clang", "-Oz", "-target", "arm64-apple-macos15.0", stub_c, "-o", empty_app / "Contents/MacOS/EmptyHost")
    host_plist = {
        "CFBundleIdentifier": "com.jonathanrreed.simplemd-blood.emptyhost",
        "CFBundleName": "EmptyHost",
        "CFBundleExecutable": "EmptyHost",
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "0.6.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "15.0",
        "UTExportedTypeDeclarations": [
            {
                "UTTypeIdentifier": EMPTY_VIEW_UTI,
                "UTTypeDescription": "Empty View Probe",
                "UTTypeConformsTo": ["public.data", "public.content"],
                "UTTypeTagSpecification": {"public.filename-extension": ["qlview"]},
            },
            {
                "UTTypeIdentifier": EMPTY_RTF_UTI,
                "UTTypeDescription": "Empty RTF Probe",
                "UTTypeConformsTo": ["public.data", "public.content"],
                "UTTypeTagSpecification": {"public.filename-extension": ["qlrtf"]},
            },
        ],
    }
    (empty_app / "Contents/Info.plist").write_bytes(plistlib.dumps(host_plist, fmt=plistlib.FMT_XML))

    entitlements = blood_dir / "app/native/preview/preview.entitlements"
    empty_src = src_dir / "empty_ext.m"

    # EmptyView.appex
    ev_dir = empty_app / "Contents/PlugIns/EmptyView.appex"
    (ev_dir / "Contents/MacOS").mkdir(parents=True)
    ev_plist = {
        "CFBundleIdentifier": EMPTY_VIEW_ID,
        "CFBundleName": "EmptyView",
        "CFBundleExecutable": "EmptyView",
        "CFBundlePackageType": "XPC!",
        "CFBundleShortVersionString": "0.6.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "15.0",
        "NSExtension": {
            "NSExtensionPointIdentifier": "com.apple.quicklook.preview",
            "NSExtensionPrincipalClass": "EmptyViewController",
            "NSExtensionAttributes": {
                "QLSupportsSearchableItems": False,
                "QLSupportedContentTypes": [EMPTY_VIEW_UTI],
            },
        },
    }
    (ev_dir / "Contents/Info.plist").write_bytes(plistlib.dumps(ev_plist, fmt=plistlib.FMT_XML))
    run(
        "xcrun", "clang", "-Oz", "-fobjc-arc", "-Wall", "-Werror",
        "-target", "arm64-apple-macos15.0", "-fapplication-extension", "-e", "_NSExtensionMain",
        "-DEMPTY_MODE=0", "-Wl,-dead_strip",
        "-framework", "Foundation", "-framework", "AppKit", "-framework", "QuickLookUI", "-framework", "UniformTypeIdentifiers",
        empty_src, "-o", ev_dir / "Contents/MacOS/EmptyView",
    )
    run("strip", "-x", ev_dir / "Contents/MacOS/EmptyView", check=False)
    run("codesign", "--force", "--entitlements", entitlements, "--generate-entitlement-der", "--sign", "-", ev_dir)

    # EmptyRTF.appex (QLIsDataBasedPreview = true, UTTypeRTF, NO HTML, NO web view)
    er_dir = empty_app / "Contents/PlugIns/EmptyRTF.appex"
    (er_dir / "Contents/MacOS").mkdir(parents=True)
    er_plist = {
        "CFBundleIdentifier": EMPTY_RTF_ID,
        "CFBundleName": "EmptyRTF",
        "CFBundleExecutable": "EmptyRTF",
        "CFBundlePackageType": "XPC!",
        "CFBundleShortVersionString": "0.6.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "15.0",
        "NSExtension": {
            "NSExtensionPointIdentifier": "com.apple.quicklook.preview",
            "NSExtensionPrincipalClass": "EmptyRTFProvider",
            "NSExtensionAttributes": {
                "QLIsDataBasedPreview": True,
                "QLSupportsSearchableItems": False,
                "QLSupportedContentTypes": [EMPTY_RTF_UTI],
            },
        },
    }
    (er_dir / "Contents/Info.plist").write_bytes(plistlib.dumps(er_plist, fmt=plistlib.FMT_XML))
    run(
        "xcrun", "clang", "-Oz", "-fobjc-arc", "-Wall", "-Werror",
        "-target", "arm64-apple-macos15.0", "-fapplication-extension", "-e", "_NSExtensionMain",
        "-DEMPTY_MODE=1", "-Wl,-dead_strip",
        "-framework", "Foundation", "-framework", "AppKit", "-framework", "QuickLookUI", "-framework", "UniformTypeIdentifiers",
        empty_src, "-o", er_dir / "Contents/MacOS/EmptyRTF",
    )
    run("strip", "-x", er_dir / "Contents/MacOS/EmptyRTF", check=False)
    run("codesign", "--force", "--entitlements", entitlements, "--generate-entitlement-der", "--sign", "-", er_dir)

    run("codesign", "--force", "--sign", "-", empty_app)
    run("codesign", "--verify", "--deep", "--strict", empty_app)
    run(LSREGISTER, "-f", empty_app, timeout=60)
    run("pluginkit", "-a", ev_dir, timeout=30)
    run("pluginkit", "-a", er_dir, timeout=30)
    run("pluginkit", "-e", "use", "-i", EMPTY_VIEW_ID, timeout=30)
    run("pluginkit", "-e", "use", "-i", EMPTY_RTF_ID, timeout=30)

    run("qlmanage", "-r", check=False, timeout=30)
    run("qlmanage", "-r", "cache", check=False, timeout=30)
    time.sleep(2.0)

    return {
        "before": before,
        "after": after,
        "delta": {
            "installed_bytes": after["installed_bytes"] - before["installed_bytes"],
            "zip_bytes": after["zip_bytes"] - before["zip_bytes"],
            "dmg_bytes": after["dmg_bytes"] - before["dmg_bytes"],
        },
        "empty_view_bin_bytes": (ev_dir / "Contents/MacOS/EmptyView").stat().st_size,
        "empty_rtf_bin_bytes": (er_dir / "Contents/MacOS/EmptyRTF").stat().st_size,
    }


def make_note(w1: str, w2: str, idx: int) -> str:
    return (
        f"# {w1} {w2} NOTE {idx:02d}\n\n"
        f"The lantern burns beside the stone pier for **{w1} {w2}** with `blood/` and `~/Downloads/Simple-md`.\n\n"
        "## Evening Watch\n\n"
        "- Check the north mooring lines before dusk\n"
        "- Confirm the radio channel stays clear on sixteen\n"
        "- Record wind gusts and visibility across the outer channel\n\n"
        "| Station | High Tide | Low Tide | Depth |\n"
        "| --- | ---: | ---: | ---: |\n"
        "| North Pier | 06:18 | 12:41 | 4.8 m |\n"
        "| Birch Cove | 06:34 | 12:55 | 3.6 m |\n\n"
        "```python\n"
        "def watch_window(tide_minutes, margin=15):\n"
        "    return tide_minutes - margin, tide_minutes + margin\n"
        "```\n\n"
        "> Keep a dry spare lamp in the boathouse locker whenever fog rolls in.\n\n"
        "Clear skies over the stone pier and harbour basin. " + ("x" * (idx * 17)) + "\n"
    )


def make_5mb_note(w1: str, w2: str, idx: int) -> str:
    lines = [f"# {w1} {w2} DIARY {idx:02d}\n\nOpening observation beside the stone pier.\n\n"]
    size = len(lines[0])
    day = 1
    while size < 5_000_000:
        chunk = f"## Day {day}\n\nNo change near the stone pier. The leaves face the morning light.\n\n"
        lines.append(chunk)
        size += len(chunk)
        day += 1
    return "".join(lines)


def prepare_finder(notes_dir: Path) -> None:
    run("defaults", "write", "com.apple.finder", "ShowPreviewPane", "-bool", "false", check=False)
    run("killall", "Finder", check=False, timeout=15)
    time.sleep(2.5)
    script = f"""
tell application "Finder"
    activate
    close every window
    open (POSIX file {json.dumps(str(notes_dir))} as alias)
    delay 0.5
    set current view of front Finder window to list view
    set toolbar visible of front Finder window to false
    set sidebar width of front Finder window to 0
    set bounds of front Finder window to {{20, 40, 320, 420}}
end tell
"""
    run("osascript", "-e", script, timeout=30)
    time.sleep(1.0)


def select_in_finder(notes_dir: Path, path: Path) -> None:
    script = f"""
tell application "Finder"
    activate
    if (count of Finder windows) is 0 then
        open (POSIX file {json.dumps(str(notes_dir))} as alias)
        delay 0.3
        set current view of front Finder window to list view
        set toolbar visible of front Finder window to false
        set sidebar width of front Finder window to 0
        set bounds of front Finder window to {{20, 40, 320, 420}}
    end if
    select (POSIX file {json.dumps(str(path))} as alias)
end tell
"""
    run("osascript", "-e", script, timeout=20)
    time.sleep(0.12)


def stats_of(values: List[float]) -> Optional[Dict[str, float]]:
    if not values:
        return None
    s = sorted(values)
    p95_idx = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
    return {
        "n": len(s),
        "median": round(statistics.median(s), 1),
        "p95": round(s[p95_idx], 1),
        "min": round(s[0], 1),
        "max": round(s[-1], 1),
    }


def fmt_stat(st: Optional[Dict[str, float]]) -> str:
    if not st:
        return "-"
    if st["n"] == 1:
        return f"{st['median']:.0f}"
    return f"{st['median']:.0f} ({st['min']:.0f}-{st['max']:.0f})"


CASE_ORDER = [
    "txt_purged", "txt_warm",
    "empty_view_first", "empty_view_purged", "empty_view_cold", "empty_view_warm",
    "empty_rtf_first", "empty_rtf_purged", "empty_rtf_cold", "empty_rtf_warm",
    "ours_first", "ours_small_purged", "ours_small_cold", "ours_small_warm",
    "ours_agents_cold", "ours_agents_warm",
    "ours_big5mb_cold", "ours_big5mb_warm",
]


def summarize(presses: List[Dict[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for case in CASE_ORDER:
        rows = [p for p in presses if p.get("case") == case]
        ok = [p for p in rows if p.get("outcome") == "ok" and isinstance(p.get("word_ms"), (int, float))]
        out[case] = {
            "total": len(rows),
            "ok": len(ok),
            "word_ms": stats_of([float(r["word_ms"]) for r in ok]),
            "panel_ms": stats_of([float(r["panel_ms"]) for r in ok if isinstance(r.get("panel_ms"), (int, float))]),
        }
    return out


def benchmark_thumbnails(ql_thumb: Path, notes: Dict[str, Path], pics_dir: Path) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for kind in ("small", "agents", "big5mb"):
        pa = notes[f"{kind}_a"]
        pb = notes[f"{kind}_b"]
        cold_vals, warm_vals = [], []
        for r in range(1, 6):
            kill_and_wait("BloodThumbnail")
            save = str(pics_dir / f"thumb-{kind}.png") if r == 1 else ""
            cmd1 = [ql_thumb, pa] + ([save] if save else [])
            p1 = json.loads(run(*cmd1, timeout=30).stdout.strip())
            if p1.get("ok"):
                cold_vals.append(float(p1["ms"]))
            p2 = json.loads(run(ql_thumb, pb, timeout=30).stdout.strip())
            if p2.get("ok"):
                warm_vals.append(float(p2["ms"]))
        out[kind] = {"cold_ms": stats_of(cold_vals), "warm_ms": stats_of(warm_vals)}
    return out


def capture_pictures(
    ql_press: Path, notes_dir: Path, showcase_md: Path, agents_md: Path, showcase_rtf: Path, pics_dir: Path
) -> None:
    exe = "/Applications/SimpleMD.app/Contents/MacOS/simplemd-blood"
    for mode, is_dark in (("light", False), ("dark", True)):
        run(
            exe, "--headless-render", showcase_md, pics_dir / f"read-view-{mode}.png",
            "--width", "720", "--height", "820", "--theme", mode,
            check=False, timeout=30,
        )
        run(
            "osascript", "-e",
            f'tell application "System Events" to tell appearance preferences to set dark mode to {"true" if is_dark else "false"}',
            check=False, timeout=15,
        )
        time.sleep(0.8)

        # Ours on Showcase.md
        kill_and_wait("BloodPreview")
        select_in_finder(notes_dir, showcase_md)
        run(
            ql_press, "--press", "--variant", f"pic-showcase-{mode}", "--press-num", "1",
            "--expect1", "Ferry", "--expect2", "Birch",
            "--capture-ms", "2200", "--save-color", pics_dir / f"finder-showcase-{mode}.png",
            check=False, timeout=60,
        )

        # Ours on AGENTS.md (verifies top-of-note scroll AND inline-code pill height!)
        kill_and_wait("BloodPreview")
        select_in_finder(notes_dir, agents_md)
        run(
            ql_press, "--press", "--variant", f"pic-agents-{mode}", "--press-num", "1",
            "--expect1", "SimpleMD", "--expect2", "rules",
            "--capture-ms", "2200", "--save-color", pics_dir / f"finder-agents-{mode}.png",
            check=False, timeout=60,
        )

        # Data-based RTF look comparison
        kill_and_wait("EmptyRTF")
        select_in_finder(notes_dir, showcase_rtf)
        run(
            ql_press, "--press", "--variant", f"pic-rtf-{mode}", "--press-num", "1",
            "--expect1", "Ferry", "--expect2", "Birch",
            "--capture-ms", "2200", "--save-color", pics_dir / f"finder-rtf-{mode}.png",
            check=False, timeout=60,
        )

    run(
        "osascript", "-e",
        'tell application "System Events" to tell appearance preferences to set dark mode to false',
        check=False, timeout=15,
    )
    time.sleep(0.5)


def render_markdown(
    mac_id: str,
    env_info: Dict[str, Any],
    sizes: Dict[str, Any],
    selftest: List[Dict[str, Any]],
    summary: Dict[str, Any],
    thumbs: Optional[Dict[str, Any]],
    status_note: str,
) -> str:
    st_ok = sum(1 for r in selftest if r.get("outcome") == "ok")
    lines = [
        f"# Finder Preview Step 2 Proof (Shared `pkg/markdown` + `purge` Comparison) — Mac {mac_id}",
        "",
        f"Status: {status_note}. macOS {env_info.get('macos_version')}, "
        f"display {env_info.get('screen_width_pt')}x{env_info.get('screen_height_pt')} "
        f"@{env_info.get('scale')}x ({env_info.get('hz')} Hz), "
        f"start load_avg={env_info.get('quiet', {}).get('end_load')}, "
        f"purge_ok={env_info.get('purge_ok')}, `.txt` self-test={st_ok}/{len(selftest)}.",
        "",
        "## Preview latency — median (min-max) ms",
        "",
        "| Case | Word on screen (ms) | Panel open (ms) | ok |",
        "| --- | ---: | ---: | ---: |",
    ]
    for case in CASE_ORDER:
        m = summary[case]
        if m["total"] == 0:
            continue
        lines.append(f"| `{case}` | {fmt_stat(m['word_ms'])} | {fmt_stat(m['panel_ms'])} | {m['ok']}/{m['total']} |")

    b, a, d = sizes["before"], sizes["after"], sizes["delta"]
    lines += [
        "",
        "## Bundle & download size (budget <= +150 KB ULMO `.dmg`)",
        "",
        f"- Installed `SimpleMD.app`: {b['installed_bytes']:,} -> {a['installed_bytes']:,} B ({d['installed_bytes']:+,} B / {d['installed_bytes']/1024:+.1f} KiB)",
        f"- Zip archive: {b['zip_bytes']:,} -> {a['zip_bytes']:,} B ({d['zip_bytes']:+,} B / {d['zip_bytes']/1024:+.1f} KiB)",
        f"- **ULMO `.dmg`**: {b['dmg_bytes']:,} -> {a['dmg_bytes']:,} B (**{d['dmg_bytes']:+,} B / {d['dmg_bytes']/1024:+.1f} KiB**)",
        f"- Components: `libBloodPreview.dylib` {a.get('dylib_bytes', 0):,} B, `BloodPreview` {a.get('preview_bin_bytes', 0):,} B, `BloodThumbnail` {a.get('thumbnail_bin_bytes', 0):,} B",
        "- Prior run-2 baseline (separate Obj-C parser + Swift thumbnail): installed +290,532 B, zip +81,241 B, ULMO `.dmg` +57,104 B",
    ]
    if thumbs:
        lines += ["", "## Thumbnails (`BloodThumbnail.appex`, Obj-C sharing `libBloodPreview.dylib`, 5 rounds)", ""]
        for k in ("small", "agents", "big5mb"):
            t = thumbs[k]
            lines.append(f"- `{k}`: cold {fmt_stat(t['cold_ms'])} ms, warm {fmt_stat(t['warm_ms'])} ms")
    lines.append("")
    return "\n".join(lines)


def write_checkpoint(
    out_dir: Path,
    mac_id: str,
    env_info: Dict[str, Any],
    sizes: Dict[str, Any],
    selftest: List[Dict[str, Any]],
    presses: List[Dict[str, Any]],
    thumbs: Optional[Dict[str, Any]],
    status_note: str,
) -> None:
    summary = summarize(presses)
    (out_dir / "raw.json").write_text(
        json.dumps({"mac": mac_id, "env": env_info, "sizes": sizes, "selftest": selftest,
                    "thumbs": thumbs, "presses": presses}, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.json").write_text(
        json.dumps({"mac": mac_id, "env": env_info, "sizes": sizes, "selftest": selftest,
                    "thumbs": thumbs, "summary": summary, "status_note": status_note}, indent=2),
        encoding="utf-8",
    )
    md = render_markdown(mac_id, env_info, sizes, selftest, summary, thumbs, status_note)
    (out_dir / "summary.md").write_text(md, encoding="utf-8")


def main() -> None:
    require_hosted_mac()
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mac", default="1")
    parser.add_argument("--purged", type=int, default=10)
    parser.add_argument("--cold", type=int, default=10)
    parser.add_argument("--warm", type=int, default=10)
    args = parser.parse_args()

    out_dir = args.out.resolve()
    pics_dir = out_dir / "pictures"
    out_dir.mkdir(parents=True, exist_ok=True)
    pics_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = Path(os.environ.get("RUNNER_TEMP", "/tmp")).resolve() / "preview-step2-bench"
    temp_dir.mkdir(parents=True, exist_ok=True)
    src_dir = Path(__file__).resolve().parent
    blood_dir = src_dir.parents[1]

    ql_press, ql_thumb = compile_helpers(src_dir, temp_dir)
    env_info = json.loads(run(ql_press, "--check", timeout=30).stdout.strip())
    env_info["macos_version"] = run("sw_vers", "-productVersion", timeout=15).stdout.strip()
    purge_ok, purge_ms = purge_disk_cache()
    env_info["purge_ok"] = purge_ok
    env_info["purge_ms"] = purge_ms

    sizes = build_and_install_apps(blood_dir, src_dir, temp_dir)
    plugins_txt = run("pluginkit", "-m", "-v", "-p", "com.apple.quicklook.preview", check=False, timeout=20).stdout
    (out_dir / "pluginkit.txt").write_text(plugins_txt, encoding="utf-8")

    notes_dir = Path.home() / "PreviewStep2Notes"
    if notes_dir.exists():
        shutil.rmtree(notes_dir)
    notes_dir.mkdir(parents=True)

    selftest_files = []
    for i, (w1, w2) in enumerate([("HARBOR", "BEACON"), ("MAPLE", "RIDGE"), ("CEDAR", "COVE")], 1):
        p = notes_dir / f"selftest-{i:02d}.txt"
        p.write_text(make_note(w1, w2, i), encoding="utf-8")
        selftest_files.append((p, w1, w2))

    def make_series(prefix: str, ext: str, count: int, start_idx: int = 1) -> List[Tuple[Path, str, str]]:
        out = []
        for i in range(start_idx, start_idx + count):
            w1, w2 = HEADING_WORDS[(i + len(prefix)) % len(HEADING_WORDS)]
            p = notes_dir / f"{prefix}-{i:02d}.{ext}"
            p.write_text(make_note(w1, w2, i), encoding="utf-8")
            out.append((p, w1, w2))
        return out

    txt_purged = make_series("txt-p", "txt", args.purged)
    txt_warm = make_series("txt-w", "txt", args.warm + 1, start_idx=0)

    ev_first = make_series("ev-first", "qlview", 1)[0]
    ev_purged = make_series("ev-p", "qlview", args.purged)
    ev_cold = make_series("ev-c", "qlview", args.cold)
    ev_warm = make_series("ev-w", "qlview", args.warm + 1, start_idx=0)

    er_first = make_series("er-first", "qlrtf", 1)[0]
    er_purged = make_series("er-p", "qlrtf", args.purged)
    er_cold = make_series("er-c", "qlrtf", args.cold)
    er_warm = make_series("er-w", "qlrtf", args.warm + 1, start_idx=0)

    ours_first = make_series("ours-first", "md", 1)[0]
    ours_purged = make_series("ours-p", "md", args.purged)
    ours_cold = make_series("ours-c", "md", args.cold)
    ours_warm = make_series("ours-w", "md", args.warm + 1, start_idx=0)

    agents_text = (blood_dir / "AGENTS.md").read_text(encoding="utf-8")
    agents_a = notes_dir / "agents-a.md"
    agents_b = notes_dir / "agents-b.md"
    agents_a.write_text(agents_text, encoding="utf-8")
    agents_b.write_text(agents_text + "\n", encoding="utf-8")

    big_a = notes_dir / "big5mb-a.md"
    big_b = notes_dir / "big5mb-b.md"
    big_a.write_text(make_5mb_note("CEDAR", "BEACON", 1), encoding="utf-8")
    big_b.write_text(make_5mb_note("MAPLE", "HARBOR", 2), encoding="utf-8")

    showcase_md = notes_dir / "Showcase.md"
    showcase_md.write_text(SHOWCASE_MD, encoding="utf-8")
    showcase_rtf = notes_dir / "showcase-editorial.qlrtf"
    showcase_rtf.write_text("# Ferry to Birch Island\n", encoding="utf-8")

    env_info["quiet"] = wait_until_quiet(max_wait_s=90.0, target_load=5.0)
    prepare_finder(notes_dir)

    selftest_rows: List[Dict[str, Any]] = []
    presses: List[Dict[str, Any]] = []
    thumbs: Optional[Dict[str, Any]] = None

    def do_press(
        case: str,
        item: Tuple[Path, str, str],
        idx: int,
        kill_exec: Optional[str],
        do_purge: bool,
        cap_ms: int,
        save_pic: bool = False,
        target_list: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        path, w1, w2 = item
        if kill_exec:
            kill_and_wait(kill_exec)
        if do_purge:
            purge_disk_cache()
        select_in_finder(notes_dir, path)
        pic = pics_dir / f"{case}-{idx:02d}.png"
        proc = run(
            ql_press, "--press",
            "--variant", case, "--press-num", str(idx),
            "--expect1", w1, "--expect2", w2,
            "--capture-ms", str(cap_ms),
            "--save-last", str(pic),
            check=False, timeout=90,
        )
        line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "{}"
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            row = {"outcome": "bad_json", "raw": line[:200]}
        if row.get("outcome") == "ok" and not save_pic:
            pic.unlink(missing_ok=True)
        row.update(case=case, idx=idx, file=path.name, purged=do_purge, load_avg=round(os.getloadavg()[0], 2))
        (target_list if target_list is not None else presses).append(row)
        w = row.get("word_ms")
        p = row.get("panel_ms")
        print(
            f"  {case:20s} #{idx:02d}: {row.get('outcome'):8s} "
            f"word={f'{w:.1f}ms' if isinstance(w, (int, float)) else '-':>8s} "
            f"panel={f'{p:.1f}ms' if isinstance(p, (int, float)) else '-':>7s}",
            flush=True,
        )
        time.sleep(0.15)
        return row

    # 1. Self-test on 3 plain .txt files.
    print("\n[Self-test] Proving ql_press on 3 plain .txt files...", flush=True)
    for i, item in enumerate(selftest_files, 1):
        row = do_press("selftest_txt", item, i, None, False, 2000, save_pic=True, target_list=selftest_rows)
        if row.get("outcome") != "ok":
            write_checkpoint(out_dir, args.mac, env_info, sizes, selftest_rows, presses, thumbs, f"selftest failed on {i}/3")
            raise SystemExit(f"ql_press .txt self-test failed on press {i}/3")
    print("  Self-test PASSED (3/3).", flush=True)

    # 2. Apple .txt (after purge + warm).
    print("\n[Phase 1] Apple .txt after purge & warm...", flush=True)
    for i, item in enumerate(txt_purged, 1):
        do_press("txt_purged", item, i, None, True, 2500, save_pic=(i == 1))
    do_press("txt_warm_setup", txt_warm[0], 0, None, False, 1800)
    for i, item in enumerate(txt_warm[1:], 1):
        do_press("txt_warm", item, i, None, False, 1500, save_pic=(i == 1))
    write_checkpoint(out_dir, args.mac, env_info, sizes, selftest_rows, presses, thumbs, "Apple .txt done")

    # 3. EmptyView.appex (first + purged + cold + warm).
    print("\n[Phase 2] EmptyView.appex (first, purged, cold, warm)...", flush=True)
    do_press("empty_view_first", ev_first, 1, "EmptyView", True, 3500, save_pic=True)
    for i, item in enumerate(ev_purged, 1):
        do_press("empty_view_purged", item, i, "EmptyView", True, 2800, save_pic=(i == 1))
    for i, item in enumerate(ev_cold, 1):
        do_press("empty_view_cold", item, i, "EmptyView", False, 2000)
    kill_and_wait("EmptyView")
    do_press("ev_warm_setup", ev_warm[0], 0, None, False, 1800)
    for i, item in enumerate(ev_warm[1:], 1):
        do_press("empty_view_warm", item, i, None, False, 1500)
    kill_and_wait("EmptyView")
    write_checkpoint(out_dir, args.mac, env_info, sizes, selftest_rows, presses, thumbs, "EmptyView done")

    # 4. EmptyRTF.appex (QLIsDataBasedPreview, UTTypeRTF: first + purged + cold + warm).
    print("\n[Phase 3] EmptyRTF.appex (data-based RTF: first, purged, cold, warm)...", flush=True)
    do_press("empty_rtf_first", er_first, 1, "EmptyRTF", True, 3500, save_pic=True)
    for i, item in enumerate(er_purged, 1):
        do_press("empty_rtf_purged", item, i, "EmptyRTF", True, 2800, save_pic=(i == 1))
    for i, item in enumerate(er_cold, 1):
        do_press("empty_rtf_cold", item, i, "EmptyRTF", False, 2000)
    kill_and_wait("EmptyRTF")
    do_press("er_warm_setup", er_warm[0], 0, None, False, 1800)
    for i, item in enumerate(er_warm[1:], 1):
        do_press("empty_rtf_warm", item, i, None, False, 1500)
    kill_and_wait("EmptyRTF")
    write_checkpoint(out_dir, args.mac, env_info, sizes, selftest_rows, presses, thumbs, "EmptyRTF done")

    # 5. Ours: BloodPreview.appex (first + purged + cold + warm + AGENTS.md + 5 MB).
    print("\n[Phase 4] BloodPreview.appex (first, purged, cold, warm, AGENTS.md, 5 MB)...", flush=True)
    do_press("ours_first", ours_first, 1, "BloodPreview", True, 3500, save_pic=True)
    for i, item in enumerate(ours_purged, 1):
        do_press("ours_small_purged", item, i, "BloodPreview", True, 2800, save_pic=(i == 1))
    for i, item in enumerate(ours_cold, 1):
        do_press("ours_small_cold", item, i, "BloodPreview", False, 2000, save_pic=(i == 1))
    kill_and_wait("BloodPreview")
    do_press("ours_warm_setup", ours_warm[0], 0, None, False, 1800)
    for i, item in enumerate(ours_warm[1:], 1):
        do_press("ours_small_warm", item, i, None, False, 1500, save_pic=(i == 1))
    write_checkpoint(out_dir, args.mac, env_info, sizes, selftest_rows, presses, thumbs, "Ours small done")

    for i in range(1, 6):
        do_press("ours_agents_cold", (agents_a, "SimpleMD", "rules"), i, "BloodPreview", False, 2000, save_pic=(i == 1))
        do_press("ours_agents_warm", (agents_b, "SimpleMD", "rules"), i, None, False, 1600, save_pic=(i == 1))
    for i in range(1, 6):
        do_press("ours_big5mb_cold", (big_a, "CEDAR", "BEACON"), i, "BloodPreview", False, 2200, save_pic=(i == 1))
        do_press("ours_big5mb_warm", (big_b, "MAPLE", "HARBOR"), i, None, False, 1600, save_pic=(i == 1))
    kill_and_wait("BloodPreview")
    write_checkpoint(out_dir, args.mac, env_info, sizes, selftest_rows, presses, thumbs, "Ours agents & 5MB done")

    # 6. Light & Dark Finder screenshots (Ours Showcase + AGENTS.md + RTF Showcase + app Read view).
    print("\n[Phase 5] Capturing Light & Dark Finder comparison pictures...", flush=True)
    capture_pictures(ql_press, notes_dir, showcase_md, agents_a, showcase_rtf, pics_dir)

    # 7. BloodThumbnail.appex timings & PNGs.
    print("\n[Phase 6] Timing BloodThumbnail.appex (shared dylib)...", flush=True)
    thumbs = benchmark_thumbnails(
        ql_thumb,
        {"small_a": ours_warm[1][0], "small_b": ours_warm[2][0], "agents_a": agents_a, "agents_b": agents_b, "big5mb_a": big_a, "big5mb_b": big_b},
        pics_dir,
    )
    print("Thumbnails:", json.dumps(thumbs), flush=True)

    write_checkpoint(out_dir, args.mac, env_info, sizes, selftest_rows, presses, thumbs, "completed")
    print("\n" + (out_dir / "summary.md").read_text(encoding="utf-8"), flush=True)


if __name__ == "__main__":
    main()
