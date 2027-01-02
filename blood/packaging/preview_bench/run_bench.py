"""Step 1 GitHub-hosted proof: can a sandboxed Quick Look preview extension
posix_spawn Contents/MacOS/simplemd-blood from its own app bundle, and is it
fast enough compared to linking pkg/markdown directly into the extension?

Refuses to run anywhere outside GitHub-hosted macOS runners.
What this proves on both Macs:
  1. Waits until machine load settles, then self-tests ql_press on 3 plain .txt
     files with distinct top-line headings. Stops immediately with pictures if
     any of the 3 fails OCR.
  2. Lists the VERY FIRST start of each newly signed binary (post sudo purge)
     apart from subsequent starts (never executes simplemd-blood after signing
     before SpawnProbe's very first press).
  3. Confirms sandbox inheritance from the child (outside file + local loopback
     listener + public 1.1.1.1:80 + note path itself) next to an unsandboxed
     control run.
  4. Honest cold starts (kill extension + sudo purge, >= 12 times), unpurged
     cold starts (kill extension, >= 10 times, total cold >= 22), and warm
     starts (extension alive, >= 20 times) for ALL THREE extensions:
       - SpawnProbe (on-demand posix_spawn of simplemd-blood)
       - SpawnEarly (early posix_spawn in init + pre-spawn after each press)
       - FallbackProbe (pkg/markdown linked directly into .appex, no child)
     Splits Finder Space-to-words latency into program/parse vs the rest.
  5. Exact system log refusal messages if macOS refuses posix_spawn.
  6. Bundle/download size deltas for thin SpawnProbe and FallbackProbe right
     next to the existing BloodPreview+BloodThumbnail baseline (+57,104 B DMG,
     +290,532 B installed).
Writes raw.json, summary.json, and summary.md after every phase/batch.
"""

import argparse
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import plistlib
import shutil
import socket
import statistics
import subprocess as sp
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from fallback_size import measure_fallback

LSREGISTER = (
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/"
    "LaunchServices.framework/Support/lsregister"
)
PROBE_ID = "com.jonathanrreed.simplemd-blood.spawnprobe"
EARLY_ID = "com.jonathanrreed.simplemd-blood.spawnearly"
FALLBACK_ID = "com.jonathanrreed.simplemd-blood.fallbackprobe"
PROBE_UTI = "com.jonathanrreed.simplemd-blood.qlprobe"
EARLY_UTI = "com.jonathanrreed.simplemd-blood.qlearly"
FALLBACK_UTI = "com.jonathanrreed.simplemd-blood.qlfb"

# Distinct, high-contrast words for top-line headings so Vision OCR on 1x
# 1024x768 screens never confuses consecutive presses.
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
    input_text: Optional[str] = None,
) -> sp.CompletedProcess:
    proc = sp.run(
        [str(a) for a in args],
        input=input_text,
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
    dt_ms = round((time.monotonic() - t0) * 1000.0, 1)
    return proc.returncode == 0, dt_ms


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


class LoopbackCounter:
    """Tiny local TCP listener used to prove sandbox blocks outbound network."""

    def __init__(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self.sock.listen(16)
        self.sock.settimeout(0.2)
        self.connections = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            self.connections += 1
            try:
                conn.close()
            except OSError:
                pass

    def close(self) -> None:
        self._stop.set()
        try:
            self.sock.close()
        except OSError:
            pass


def compile_ql_press(src_dir: Path, temp_dir: Path) -> Path:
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
    return ql_press


def make_ext_plist(bundle_id: str, name: str, executable: str, principal: str, uti: str) -> bytes:
    plist = {
        "CFBundleIdentifier": bundle_id,
        "CFBundleName": name,
        "CFBundleExecutable": executable,
        "CFBundlePackageType": "XPC!",
        "CFBundleShortVersionString": "0.6.0",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "13.0",
        "NSExtension": {
            "NSExtensionPointIdentifier": "com.apple.quicklook.preview",
            "NSExtensionPrincipalClass": principal,
            "NSExtensionAttributes": {
                "QLSupportsSearchableItems": False,
                "QLSupportedContentTypes": [uti],
            },
        },
    }
    return plistlib.dumps(plist, fmt=plistlib.FMT_XML)


def measure_dmg_delta(base_app: Path, ext_bin: Path, ext_name: str, scratch: Path) -> Dict[str, Any]:
    def pack(src_app: Path, tag: str) -> Dict[str, int]:
        img = scratch / f"img-{tag}"
        dmg = scratch / f"{tag}.dmg"
        zp = scratch / f"{tag}.zip"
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

    before = pack(base_app, f"{ext_name}-before")
    copy_app = scratch / f"SimpleMD-{ext_name}.app"
    shutil.rmtree(copy_app, ignore_errors=True)
    run("ditto", base_app, copy_app)
    plug = copy_app / f"Contents/PlugIns/{ext_name}.appex/Contents"
    (plug / "MacOS").mkdir(parents=True)
    shutil.copy2(ext_bin, plug / f"MacOS/{ext_name}")
    (plug / "Info.plist").write_bytes(make_ext_plist(PROBE_ID, ext_name, ext_name, "SpawnProbeController", PROBE_UTI))
    after = pack(copy_app, f"{ext_name}-after")
    shutil.rmtree(copy_app, ignore_errors=True)
    return {
        "before": before,
        "after": after,
        "delta": {
            "installed_bytes": after["installed_bytes"] - before["installed_bytes"],
            "zip_bytes": after["zip_bytes"] - before["zip_bytes"],
            "dmg_bytes": after["dmg_bytes"] - before["dmg_bytes"],
        },
    }


def build_and_install_probe_app(blood_dir: Path, src_dir: Path, temp_dir: Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    env = dict(os.environ, MAC_SLOT_HELD="ci")
    print("Building SimpleMD.app (plain, for baseline & probe host)...", flush=True)
    run("./app/build-app", cwd=blood_dir, env=env, timeout=300)
    app = blood_dir / "build/SimpleMD.app"

    # Measure fallback size & export the compiled FallbackProbe Mach-O binary.
    print("Building & measuring pkg/markdown-only fallback extension...", flush=True)
    fb_bin = temp_dir / "FallbackProbe_bin"
    fallback = measure_fallback(temp_dir / "fallback-measure", dmg_app=app, export_appex_bin=fb_bin)
    print("Fallback size:", json.dumps(fallback), flush=True)

    # Compile thin SpawnProbe binary and measure its DMG delta too.
    thin_bin = temp_dir / "SpawnProbe_bin"
    probe_src = src_dir / "spawn_probe.m"
    run(
        "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
        "-target", "arm64-apple-macos13.0",
        "-fapplication-extension", "-e", "_NSExtensionMain",
        "-DEARLY_SPAWN=0",
        "-framework", "Foundation", "-framework", "AppKit", "-framework", "QuickLookUI",
        probe_src, "-o", thin_bin,
        timeout=120,
    )
    run("strip", "-x", thin_bin, check=False)
    thin_delta = measure_dmg_delta(app, thin_bin, "SpawnProbe", temp_dir / "thin-dmg")
    thin_delta["bin_bytes"] = thin_bin.stat().st_size
    print("Thin SpawnProbe delta:", json.dumps(thin_delta), flush=True)

    # Patch SimpleMD.app Info.plist to export .qlprobe, .qlearly, and .qlfb UTIs.
    info_path = app / "Contents/Info.plist"
    info = plistlib.loads(info_path.read_bytes())
    exported = list(info.get("UTExportedTypeDeclarations", []))
    exported += [
        {
            "UTTypeIdentifier": PROBE_UTI,
            "UTTypeDescription": "SimpleMD Spawn Probe",
            "UTTypeConformsTo": ["public.data", "public.content"],
            "UTTypeTagSpecification": {"public.filename-extension": ["qlprobe"]},
        },
        {
            "UTTypeIdentifier": EARLY_UTI,
            "UTTypeDescription": "SimpleMD Early Spawn Probe",
            "UTTypeConformsTo": ["public.data", "public.content"],
            "UTTypeTagSpecification": {"public.filename-extension": ["qlearly"]},
        },
        {
            "UTTypeIdentifier": FALLBACK_UTI,
            "UTTypeDescription": "SimpleMD Fallback Probe",
            "UTTypeConformsTo": ["public.data", "public.content"],
            "UTTypeTagSpecification": {"public.filename-extension": ["qlfb"]},
        },
    ]
    info["UTExportedTypeDeclarations"] = exported
    info_path.write_bytes(plistlib.dumps(info, fmt=plistlib.FMT_XML))

    entitlements = blood_dir / "app/native/preview/preview.entitlements"
    specs = [
        ("SpawnProbe", PROBE_ID, "SimpleMD Spawn Probe", "SpawnProbeController", PROBE_UTI, 0),
        ("SpawnEarly", EARLY_ID, "SimpleMD Early Spawn Probe", "SpawnProbeController", EARLY_UTI, 1),
    ]
    installed_exts = []
    for exec_name, bundle_id, disp_name, principal, uti, early_flag in specs:
        ext_dir = app / f"Contents/PlugIns/{exec_name}.appex"
        (ext_dir / "Contents/MacOS").mkdir(parents=True, exist_ok=True)
        (ext_dir / "Contents/Info.plist").write_bytes(make_ext_plist(bundle_id, disp_name, exec_name, principal, uti))
        out_bin = ext_dir / f"Contents/MacOS/{exec_name}"
        run(
            "xcrun", "clang", "-O2", "-fobjc-arc", "-Wall", "-Werror",
            "-target", "arm64-apple-macos13.0",
            "-fapplication-extension", "-e", "_NSExtensionMain",
            f"-DEARLY_SPAWN={early_flag}",
            "-framework", "Foundation", "-framework", "AppKit", "-framework", "QuickLookUI",
            probe_src, "-o", out_bin,
            timeout=120,
        )
        run("strip", "-x", out_bin, check=False)
        run("codesign", "--force", "--entitlements", entitlements, "--generate-entitlement-der", "--sign", "-", ext_dir, timeout=60)
        actual_ent = run("codesign", "-d", "--entitlements", "-", "--xml", ext_dir, timeout=30).stdout
        if "com.apple.security.app-sandbox" not in actual_ent:
            raise RuntimeError(f"Sandbox entitlement missing on {ext_dir}")
        installed_exts.append((exec_name, bundle_id))

    # Install FallbackProbe.appex if its Mach-O binary built cleanly.
    if fb_bin.exists():
        ext_dir = app / "Contents/PlugIns/FallbackProbe.appex"
        (ext_dir / "Contents/MacOS").mkdir(parents=True, exist_ok=True)
        (ext_dir / "Contents/Info.plist").write_bytes(
            make_ext_plist(FALLBACK_ID, "SimpleMD Fallback Probe", "FallbackProbe", "FallbackProbeController", FALLBACK_UTI)
        )
        shutil.copy2(fb_bin, ext_dir / "Contents/MacOS/FallbackProbe")
        run("codesign", "--force", "--entitlements", entitlements, "--generate-entitlement-der", "--sign", "-", ext_dir, timeout=60)
        actual_ent = run("codesign", "-d", "--entitlements", "-", "--xml", ext_dir, timeout=30).stdout
        if "com.apple.security.app-sandbox" not in actual_ent:
            raise RuntimeError(f"Sandbox entitlement missing on {ext_dir}")
        installed_exts.append(("FallbackProbe", FALLBACK_ID))

    # Sign the outer app cleanly (gives simplemd-blood a fresh signature, NEVER run yet!).
    run("codesign", "--force", "--sign", "-", app, timeout=60)
    run("codesign", "--verify", "--deep", "--strict", "--verbose=2", app, timeout=60)

    dest = Path("/Applications/SimpleMD.app")
    if dest.exists():
        shutil.rmtree(dest)
    run("ditto", app, dest, timeout=120)
    run(LSREGISTER, "-f", dest, timeout=60)
    for exec_name, bundle_id in installed_exts:
        run("pluginkit", "-a", dest / f"Contents/PlugIns/{exec_name}.appex", timeout=30)
        run("pluginkit", "-e", "use", "-i", bundle_id, timeout=30)

    run("qlmanage", "-r", check=False, timeout=30)
    run("qlmanage", "-r", "cache", check=False, timeout=30)
    time.sleep(2.0)

    return fallback, thin_delta


def make_probe_note(w1: str, w2: str, idx: int, extra_header: str = "") -> str:
    body = (
        f"# {w1} {w2} NOTE {idx:02d}\n\n"
        f"The lantern burns beside the stone pier for {w1} {w2}.\n\n"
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
    return (extra_header + "\n" + body) if extra_header else body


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


def harvest_probe_logs(start_str: str) -> List[Dict[str, Any]]:
    proc = run(
        "/usr/bin/log", "show",
        "--start", start_str,
        "--style", "compact",
        "--predicate", 'subsystem == "com.jonathanrreed.qlspawnprobe"',
        check=False, timeout=60,
    )
    rows: List[Dict[str, Any]] = []
    seen = set()
    marker = "PROBE_JSON "
    for line in proc.stdout.splitlines():
        idx = line.find(marker)
        if idx < 0:
            continue
        raw = line[idx + len(marker):].strip()
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        key = (
            obj.get("mode"),
            obj.get("file"),
            obj.get("pid"),
            obj.get("child_pid"),
            obj.get("total_ms"),
        )
        if key in seen:
            continue
        seen.add(key)
        rows.append(obj)
    return rows


def capture_refusal_logs(start_str: str) -> str:
    pred = (
        'eventMessage CONTAINS[c] "SpawnProbe" OR '
        'eventMessage CONTAINS[c] "SpawnEarly" OR '
        'eventMessage CONTAINS[c] "simplemd-blood" OR '
        'eventMessage CONTAINS[c] "deny(" OR '
        'process == "amfid" OR '
        'sender == "Sandbox"'
    )
    proc = run(
        "/usr/bin/log", "show",
        "--start", start_str,
        "--style", "compact",
        "--predicate", pred,
        check=False, timeout=60,
    )
    lines = []
    for line in proc.stdout.splitlines():
        low = line.lower()
        if any(k in low for k in ("spawnprobe", "spawnearly", "fallbackprobe", "simplemd-blood", "simplemd.app", "sandbox", "deny(", "amfi", "exec", "posix_spawn")):
            lines.append(line)
    return "\n".join(lines[-250:])


def parse_probe_reply(reply: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {"ok": reply.startswith("OK ")}
    for tok in reply.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            try:
                out[k] = int(v)
            except ValueError:
                out[k] = v
    return out


def stats_of(values: List[float]) -> Optional[Dict[str, float]]:
    if not values:
        return None
    s = sorted(values)
    p95_idx = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
    return {
        "n": len(s),
        "median": round(statistics.median(s), 2),
        "p95": round(s[p95_idx], 2),
        "min": round(s[0], 2),
        "max": round(s[-1], 2),
    }


def fmt_stat(st: Optional[Dict[str, float]]) -> str:
    if not st:
        return "-"
    if st["n"] == 1:
        return f"{st['median']:.1f}"
    return f"{st['median']:.1f} ({st['min']:.1f}-{st['max']:.1f})"


ALL_MODES = (
    "first", "cold_purged", "cold", "warm",
    "early_first", "early_cold_purged", "early_cold", "early_warm",
    "fb_first", "fb_cold_purged", "fb_cold", "fb_warm",
)


def summarize_probe(
    probe_logs: List[Dict[str, Any]],
    finder_presses: List[Dict[str, Any]],
) -> Dict[str, Any]:
    by_file_log = {(r.get("mode"), r.get("file")): r for r in probe_logs}
    by_mode: Dict[str, Any] = {}
    for mode in ALL_MODES:
        rows = [r for r in probe_logs if r.get("mode") == mode]
        ok = [r for r in rows if r.get("spawn_rc") == 0 and r.get("exit_code") == 0 and str(r.get("reply", "")).startswith("OK ")]
        f_rows = [p for p in finder_presses if p.get("mode") == mode]
        f_ok = [p for p in f_rows if p.get("outcome") == "ok" and isinstance(p.get("word_ms"), (int, float))]
        pids = sorted({r.get("pid") for r in ok if r.get("pid") is not None})
        is_fb = mode.startswith("fb_")
        is_early = mode.startswith("early_")

        prog_vals: List[float] = []
        rest_vals: List[float] = []
        for p in f_ok:
            lr = by_file_log.get((mode, p.get("file")))
            if not lr:
                continue
            if is_fb:
                pv = float(lr.get("parse_ms", -1))
            elif is_early:
                pv = float(lr.get("prepare_to_first_byte_ms", -1))
            else:
                pv = float(lr.get("spawn_to_first_byte_ms", -1))
            if pv >= 0:
                prog_vals.append(pv)
                rest_vals.append(max(0.0, float(p["word_ms"]) - pv))

        by_mode[mode] = {
            "log_total": len(rows),
            "log_ok": len(ok),
            "finder_total": len(f_rows),
            "finder_ok": len(f_ok),
            "unique_ext_pids": len(pids),
            "early_used": sum(1 for r in ok if r.get("early_used")),
            "finder_word_ms": stats_of([float(p["word_ms"]) for p in f_ok]),
            "finder_panel_ms": stats_of([float(p["panel_ms"]) for p in f_ok if isinstance(p.get("panel_ms"), (int, float))]),
            "spawn_to_first_byte_ms": stats_of([float(r["spawn_to_first_byte_ms"]) for r in ok if float(r.get("spawn_to_first_byte_ms", -1)) >= 0]),
            "prepare_to_first_byte_ms": stats_of([float(r["prepare_to_first_byte_ms"]) for r in ok if float(r.get("prepare_to_first_byte_ms", -1)) >= 0]),
            "write_to_first_byte_ms": stats_of([float(r["write_to_first_byte_ms"]) for r in ok if float(r.get("write_to_first_byte_ms", -1)) >= 0]),
            "early_lead_ms": stats_of([float(r["early_lead_ms"]) for r in ok if r.get("early_used")]),
            "parse_ms": stats_of([float(r["parse_ms"]) for r in ok if float(r.get("parse_ms", -1)) >= 0]),
            "ext_load_to_prepare_ms": stats_of([float(r["ext_load_to_prepare_ms"]) for r in ok if float(r.get("ext_load_to_prepare_ms", -1)) >= 0]),
            "read_file_ms": stats_of([float(r["read_file_ms"]) for r in ok if float(r.get("read_file_ms", -1)) >= 0]),
            "program_ms": stats_of(prog_vals),
            "rest_ms": stats_of(rest_vals),
        }
    return by_mode


def render_markdown(
    mac_id: str,
    env_info: Dict[str, Any],
    verdict: str,
    selftest: List[Dict[str, Any]],
    control: Dict[str, Any],
    sandbox_summary: Dict[str, Any],
    timing_summary: Dict[str, Any],
    fallback: Dict[str, Any],
    thin_delta: Dict[str, Any],
    refusal_log: str,
    lingering_children: List[int],
    status_note: str,
) -> str:
    st_ok = sum(1 for r in selftest if r.get("outcome") == "ok")
    lines = [
        f"# Finder Preview Step 1 Proof (Spawn vs Linked `pkg/markdown`) — Mac {mac_id}",
        "",
        f"**Verdict: `{verdict}`** ({status_note})",
        f"macOS {env_info.get('macos_version')}, display {env_info.get('screen_width_pt')}x{env_info.get('screen_height_pt')} "
        f"@{env_info.get('scale')}x ({env_info.get('hz')} Hz), "
        f"start load_avg={env_info.get('quiet', {}).get('end_load')}, "
        f"purge_ok={env_info.get('purge_ok')}, `.txt` self-test={st_ok}/{len(selftest)}.",
        "",
        "## Very first start on the machine (newly signed, post `sudo purge`, listed apart)",
        "",
        "| Extension | Finder word (ms) | Program / parse (ms) | The rest (ms) | Ext load->prep (ms) | Finder panel (ms) | ok |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for label, mode in (
        ("SpawnProbe (first `simplemd-blood`)", "first"),
        ("SpawnEarly (early child in `init`)", "early_first"),
        ("FallbackProbe (`pkg/markdown` linked)", "fb_first"),
    ):
        m = timing_summary[mode]
        prog = m["parse_ms"] if mode.startswith("fb_") else (m["prepare_to_first_byte_ms"] if mode.startswith("early_") else m["spawn_to_first_byte_ms"])
        lines.append(
            f"| {label} | {fmt_stat(m['finder_word_ms'])} | {fmt_stat(prog)} | {fmt_stat(m['rest_ms'])} | "
            f"{fmt_stat(m['ext_load_to_prepare_ms'])} | {fmt_stat(m['finder_panel_ms'])} | "
            f"F:{m['finder_ok']}/{m['finder_total']} L:{m['log_ok']}/{m['log_total']} |"
        )

    lines += [
        "",
        "## Cold (`sudo purge` + killed) vs Cold (killed) vs Warm — median (min-max) ms",
        "",
        "| Case | Finder word (ms) | Program / parse (ms) | The rest (ms) | spawn->1st (ms) | write->1st (ms) | Finder ok | Log ok | PIDs |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for mode in (
        "cold_purged", "cold", "warm",
        "early_cold_purged", "early_cold", "early_warm",
        "fb_cold_purged", "fb_cold", "fb_warm",
    ):
        m = timing_summary[mode]
        prog = m["parse_ms"] if mode.startswith("fb_") else (m["prepare_to_first_byte_ms"] if mode.startswith("early_") else m["spawn_to_first_byte_ms"])
        lines.append(
            f"| `{mode}` | {fmt_stat(m['finder_word_ms'])} | {fmt_stat(prog)} | {fmt_stat(m['rest_ms'])} | "
            f"{fmt_stat(m['spawn_to_first_byte_ms'])} | {fmt_stat(m['write_to_first_byte_ms'])} | "
            f"{m['finder_ok']}/{m['finder_total']} | {m['log_ok']}/{m['log_total']} | {m['unique_ext_pids']} |"
        )

    lines += [
        "",
        "## Sandbox inheritance check",
        "",
        f"- Unsandboxed control (`env -i simplemd-blood --preview-probe`): `{control.get('reply')}` (rc={control.get('rc')}, loopback hits={control.get('loopback_hits')})",
        f"- Sandboxed outside-file + loopback (`sandbox_outside`, {sandbox_summary.get('outside_count', 0)} runs): `{sandbox_summary.get('outside_sample')}` (loopback hits during sandbox={sandbox_summary.get('sandbox_loopback_hits')})",
        f"- Sandboxed note-path + `1.1.1.1:80` (`sandbox_note`, {sandbox_summary.get('note_count', 0)} runs): `{sandbox_summary.get('note_sample')}`",
        f"- Lingering `simplemd-blood` processes at end: `{lingering_children}`",
        "",
        "## Size comparison (budget <= 150 KB download growth)",
        "",
        "- Prior Obj-C `BloodPreview` + `BloodThumbnail` (run-2 baseline): installed +290,532 B (+283.7 KiB), zip +81,241 B (+79.3 KiB), ULMO `.dmg` +57,104 B (+55.8 KiB)",
    ]
    if isinstance(thin_delta, dict) and "delta" in thin_delta:
        td = thin_delta["delta"]
        lines.append(
            f"- Thin `SpawnProbe.appex` (`posix_spawn`, binary {thin_delta.get('bin_bytes', 0):,} B): "
            f"installed {td['installed_bytes']:+,} B ({td['installed_bytes']/1024:+.1f} KiB), "
            f"zip {td['zip_bytes']:+,} B ({td['zip_bytes']/1024:+.1f} KiB), "
            f"ULMO `.dmg` {td['dmg_bytes']:+,} B ({td['dmg_bytes']/1024:+.1f} KiB)"
        )
    dmg = fallback.get("dmg_delta")
    if isinstance(dmg, dict) and "delta" in dmg:
        d = dmg["delta"]
        fb_bin_sz = fallback.get("appex_with_markdown_opt_z", {}).get("installed_bytes", 0)
        lines.append(
            f"- Fallback `FallbackProbe.appex` (`pkg/markdown` linked, binary {fb_bin_sz:,} B): "
            f"installed {d['installed_bytes']:+,} B ({d['installed_bytes']/1024:+.1f} KiB), "
            f"zip {d['zip_bytes']:+,} B ({d['zip_bytes']/1024:+.1f} KiB), "
            f"ULMO `.dmg` {d['dmg_bytes']:+,} B ({d['dmg_bytes']/1024:+.1f} KiB)"
        )
    for key in ("appex_with_markdown_opt_z", "staticlib_opt_z", "exe_opt_z", "exe_release"):
        item = fallback.get(key)
        if not isinstance(item, dict):
            continue
        if "error" in item:
            lines.append(f"- `{key}`: ERROR `{item['error']}`: `{item.get('stderr', '')[:200]}`")
        else:
            inst = item.get("installed_bytes", 0)
            zp = item.get("zip_bytes", 0)
            lines.append(f"- `{key}`: installed {inst:,} B ({inst/1024:.1f} KiB), zip {zp:,} B ({zp/1024:.1f} KiB)")

    if refusal_log.strip():
        lines += [
            "",
            "## System log (refusal / sandbox messages)",
            "",
            "```text",
            refusal_log.strip()[:6000],
            "```",
        ]
    lines.append("")
    return "\n".join(lines)


def write_checkpoint(
    out_dir: Path,
    mac_id: str,
    env_info: Dict[str, Any],
    verdict: str,
    selftest: List[Dict[str, Any]],
    control: Dict[str, Any],
    sandbox_summary: Dict[str, Any],
    probe_logs: List[Dict[str, Any]],
    finder_presses: List[Dict[str, Any]],
    fallback: Dict[str, Any],
    thin_delta: Dict[str, Any],
    refusal_log: str,
    lingering_children: List[int],
    status_note: str,
) -> None:
    timing_summary = summarize_probe(probe_logs, finder_presses)
    (out_dir / "raw.json").write_text(
        json.dumps({
            "mac": mac_id,
            "verdict": verdict,
            "env": env_info,
            "selftest": selftest,
            "control": control,
            "sandbox_summary": sandbox_summary,
            "fallback": fallback,
            "thin_delta": thin_delta,
            "lingering_children": lingering_children,
            "probe_logs": probe_logs,
            "finder_presses": finder_presses,
        }, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.json").write_text(
        json.dumps({
            "mac": mac_id,
            "verdict": verdict,
            "env": env_info,
            "selftest": selftest,
            "control": control,
            "sandbox_summary": sandbox_summary,
            "timing_summary": timing_summary,
            "fallback": fallback,
            "thin_delta": thin_delta,
            "lingering_children": lingering_children,
            "status_note": status_note,
        }, indent=2),
        encoding="utf-8",
    )
    md = render_markdown(
        mac_id, env_info, verdict, selftest, control, sandbox_summary,
        timing_summary, fallback, thin_delta, refusal_log, lingering_children, status_note,
    )
    (out_dir / "summary.md").write_text(md, encoding="utf-8")


def main() -> None:
    require_hosted_mac()
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mac", default="1")
    parser.add_argument("--purged-cold", type=int, default=12)
    parser.add_argument("--cold", type=int, default=10)
    parser.add_argument("--warm", type=int, default=20)
    args = parser.parse_args()

    out_dir = args.out.resolve()
    pics_dir = out_dir / "pictures"
    out_dir.mkdir(parents=True, exist_ok=True)
    pics_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = Path(os.environ.get("RUNNER_TEMP", "/tmp")).resolve() / "preview-spawn-proof"
    temp_dir.mkdir(parents=True, exist_ok=True)
    src_dir = Path(__file__).resolve().parent
    blood_dir = src_dir.parents[1]

    run_start_str = (datetime.now() - timedelta(seconds=2)).strftime("%Y-%m-%d %H:%M:%S")

    ql_press = compile_ql_press(src_dir, temp_dir)
    env_info = json.loads(run(ql_press, "--check", timeout=30).stdout.strip())
    env_info["macos_version"] = run("sw_vers", "-productVersion", timeout=15).stdout.strip()
    purge_ok, purge_ms = purge_disk_cache()
    env_info["purge_ok"] = purge_ok
    env_info["purge_ms"] = purge_ms
    print("Environment:", json.dumps(env_info), flush=True)

    fallback, thin_delta = build_and_install_probe_app(blood_dir, src_dir, temp_dir)

    plugins_txt = run("pluginkit", "-m", "-v", "-p", "com.apple.quicklook.preview", check=False, timeout=20).stdout
    (out_dir / "pluginkit.txt").write_text(plugins_txt, encoding="utf-8")

    # Outside secret file + loopback listener for sandbox verification.
    outside_dir = Path.home() / "PreviewProbeOutside"
    outside_dir.mkdir(parents=True, exist_ok=True)
    outside_file = outside_dir / "secret.txt"
    outside_file.write_text("outside-secret-payload\n", encoding="utf-8")
    os.chmod(outside_file, 0o644)

    loopback = LoopbackCounter()
    exe_path = "/Applications/SimpleMD.app/Contents/MacOS/simplemd-blood"

    # Create probe notes directory with distinct top-line headings on every file.
    notes_dir = Path.home() / "PreviewProbeNotes"
    if notes_dir.exists():
        shutil.rmtree(notes_dir)
    notes_dir.mkdir(parents=True)

    selftest_specs = [
        ("selftest-01.txt", "HARBOR", "BEACON"),
        ("selftest-02.txt", "MAPLE", "RIDGE"),
        ("selftest-03.txt", "CEDAR", "COVE"),
    ]
    selftest_files: List[Tuple[Path, str, str]] = []
    for i, (fname, w1, w2) in enumerate(selftest_specs, 1):
        p = notes_dir / fname
        p.write_text(make_probe_note(w1, w2, i), encoding="utf-8")
        selftest_files.append((p, w1, w2))

    def make_series(prefix: str, ext: str, count: int, start_idx: int = 1) -> List[Tuple[Path, str, str]]:
        out: List[Tuple[Path, str, str]] = []
        for i in range(start_idx, start_idx + count):
            w1, w2 = HEADING_WORDS[(i + len(prefix)) % len(HEADING_WORDS)]
            p = notes_dir / f"{prefix}-{i:02d}.{ext}"
            p.write_text(make_probe_note(w1, w2, i), encoding="utf-8")
            out.append((p, w1, w2))
        return out

    first_file = make_series("first", "qlprobe", 1)[0]
    sandbox_files: List[Tuple[Path, str, str]] = []
    for i in range(1, 4):
        w1, w2 = HEADING_WORDS[i % len(HEADING_WORDS)]
        p = notes_dir / f"sandbox-{i:02d}.qlprobe"
        hdr = f"#SANDBOX_PROBE outside={outside_file} ip=127.0.0.1 port={loopback.port}"
        p.write_text(make_probe_note(w1, w2, i, extra_header=hdr), encoding="utf-8")
        sandbox_files.append((p, w1, w2))

    cold_purged_files = make_series("cold-purged", "qlprobe", args.purged_cold)
    cold_files = make_series("cold", "qlprobe", args.cold)
    warm_files = make_series("warm", "qlprobe", args.warm + 1, start_idx=0)  # 00 warmup + 01..N

    early_first_file = make_series("early-first", "qlearly", 1)[0]
    early_cold_purged_files = make_series("early-cold-purged", "qlearly", args.purged_cold)
    early_cold_files = make_series("early-cold", "qlearly", args.cold)
    early_warm_files = make_series("early-warm", "qlearly", args.warm + 1, start_idx=0)

    fb_first_file = make_series("fb-first", "qlfb", 1)[0]
    fb_cold_purged_files = make_series("fb-cold-purged", "qlfb", args.purged_cold)
    fb_cold_files = make_series("fb-cold", "qlfb", args.cold)
    fb_warm_files = make_series("fb-warm", "qlfb", args.warm + 1, start_idx=0)

    # Wait until the machine is quiet before self-test & timed rounds.
    env_info["quiet"] = wait_until_quiet(max_wait_s=90.0, target_load=5.0)
    prepare_finder(notes_dir)

    selftest_rows: List[Dict[str, Any]] = []
    finder_presses: List[Dict[str, Any]] = []
    probe_logs: List[Dict[str, Any]] = []
    control: Dict[str, Any] = {}
    sandbox_summary: Dict[str, Any] = {}
    refusal_log = ""
    verdict = "RUNNING"

    def press_item(
        mode: str,
        item: Tuple[Path, str, str],
        idx: int,
        kill_exec: Optional[str],
        do_purge: bool,
        cap_ms: int,
        save_pic: bool = False,
        record_list: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        path, w1, w2 = item
        if kill_exec:
            kill_and_wait(kill_exec)
            kill_and_wait("simplemd-blood")
        if do_purge:
            purge_disk_cache()
        select_in_finder(notes_dir, path)
        pic_path = pics_dir / f"{mode}-{idx:02d}.png"
        cmd = [
            ql_press, "--press",
            "--variant", mode,
            "--press-num", str(idx),
            "--expect1", w1,
            "--expect2", w2,
            "--capture-ms", str(cap_ms),
            "--save-last", str(pic_path),
        ]
        proc = run(*cmd, check=False, timeout=90)
        line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "{}"
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            row = {"outcome": "bad_json", "raw": line[:200]}
        if row.get("outcome") == "ok" and not save_pic:
            pic_path.unlink(missing_ok=True)
        row.update(
            mode=mode, idx=idx, file=path.name, bytes=path.stat().st_size,
            expect=f"{w1} {w2}", purged=do_purge, load_avg=round(os.getloadavg()[0], 2),
        )
        target = record_list if record_list is not None else finder_presses
        target.append(row)
        w = row.get("word_ms")
        p = row.get("panel_ms")
        print(
            f"  {mode:18s} #{idx:02d} ({w1} {w2}): {row.get('outcome'):8s} "
            f"word={f'{w:.1f}ms' if isinstance(w, (int, float)) else '-':>8s} "
            f"panel={f'{p:.1f}ms' if isinstance(p, (int, float)) else '-':>7s} "
            f"load={row['load_avg']:.1f}",
            flush=True,
        )
        time.sleep(0.15)
        return row

    try:
        # 0. Self-test ql_press on 3 plain .txt files BEFORE any counted rounds.
        print("\n[Self-test] Proving ql_press OCR on 3 plain .txt files...", flush=True)
        for i, item in enumerate(selftest_files, 1):
            row = press_item("selftest_txt", item, i, None, False, 2000, save_pic=True, record_list=selftest_rows)
            if row.get("outcome") != "ok":
                verdict = "SELFTEST_FAILED"
                write_checkpoint(
                    out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                    probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                    f".txt self-test failed on press {i}/3: {row.get('outcome')}",
                )
                print("\n" + (out_dir / "summary.md").read_text(encoding="utf-8"), flush=True)
                raise SystemExit(f"ql_press .txt self-test failed on press {i}/3 (picture saved in {pics_dir})")
        print("  Self-test PASSED (3/3 plain .txt recognized).", flush=True)

        # 1. VERY FIRST START of newly signed SpawnProbe + simplemd-blood (post sudo purge!).
        print("\n[Phase 1] Very first start of newly signed SpawnProbe + simplemd-blood (post purge)...", flush=True)
        press_item("first", first_file, 1, "SpawnProbe", True, 3500, save_pic=True)
        time.sleep(0.4)
        probe_logs = harvest_probe_logs(run_start_str)
        first_logs = [r for r in probe_logs if r.get("mode") == "first"]
        print("  Very first SpawnProbe log:", json.dumps(first_logs), flush=True)

        # 2. Sandbox inheritance check (3 starts) + unsandboxed control right after.
        print("\n[Phase 2] Sandbox inheritance verification (3 starts)...", flush=True)
        sb_hits_before = loopback.connections
        for i, item in enumerate(sandbox_files, 1):
            press_item("sandbox", item, i, "SpawnProbe", False, 2500, save_pic=(i == 1))
        time.sleep(0.4)
        probe_logs = harvest_probe_logs(run_start_str)
        sb_out = [r for r in probe_logs if r.get("mode") == "sandbox_outside"]
        sb_note = [r for r in probe_logs if r.get("mode") == "sandbox_note"]
        sandbox_summary = {
            "outside_count": len(sb_out),
            "note_count": len(sb_note),
            "outside_sample": sb_out[0].get("reply") if sb_out else "(no log entry)",
            "outside_spawn_rc": [r.get("spawn_rc") for r in sb_out],
            "outside_exit_code": [r.get("exit_code") for r in sb_out],
            "outside_term_sig": [r.get("term_sig") for r in sb_out],
            "note_sample": sb_note[0].get("reply") if sb_note else "(no log entry)",
            "sandbox_loopback_hits": loopback.connections - sb_hits_before,
        }

        # Now run the unsandboxed control (after the very first signed start has already been timed!).
        ctrl_hits_before = loopback.connections
        ctrl_proc = run(
            exe_path, "--preview-probe", str(outside_file), "127.0.0.1", str(loopback.port),
            env={}, input_text="control-bytes\n", check=False, timeout=30,
        )
        time.sleep(0.05)
        control = {
            "rc": ctrl_proc.returncode,
            "reply": ctrl_proc.stdout.strip(),
            "stderr": ctrl_proc.stderr.strip(),
            "parsed": parse_probe_reply(ctrl_proc.stdout.strip()),
            "loopback_hits": loopback.connections - ctrl_hits_before,
        }
        print("  Sandbox summary:", json.dumps(sandbox_summary), flush=True)
        print("  Unsandboxed control:", json.dumps(control), flush=True)

        spawn_ok = any(
            r.get("spawn_rc") == 0 and r.get("exit_code") == 0 and str(r.get("reply", "")).startswith("OK ")
            for r in (first_logs + sb_out)
        )

        if not spawn_ok:
            verdict = "REFUSED"
            print("\nposix_spawn REFUSED in sandbox! Capturing refusal logs, then timing FallbackProbe...", flush=True)
            press_item("early_first", early_first_file, 1, "SpawnEarly", True, 2500, save_pic=True)
            time.sleep(0.5)
            probe_logs = harvest_probe_logs(run_start_str)
            refusal_log = capture_refusal_logs(run_start_str)
            (out_dir / "refusal-log.txt").write_text(refusal_log, encoding="utf-8")
            write_checkpoint(
                out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                probe_logs, finder_presses, fallback, thin_delta, refusal_log, pgrep_exact("simplemd-blood"),
                "posix_spawn refused; running FallbackProbe benchmark",
            )
        else:
            verdict = "ALLOWED"
            write_checkpoint(
                out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                "posix_spawn allowed; measuring SpawnProbe & SpawnEarly",
            )

            # 3. SpawnProbe purged cold + unpurged cold + warm.
            print(f"\n[Phase 3] SpawnProbe purged cold ({args.purged_cold} starts)...", flush=True)
            for i, item in enumerate(cold_purged_files, 1):
                press_item("cold_purged", item, i, "SpawnProbe", True, 2500, save_pic=(i == 1))
                if i % 4 == 0 or i == len(cold_purged_files):
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                                     f"cold_purged {i}/{args.purged_cold}")

            print(f"\n[Phase 4] SpawnProbe unpurged cold ({args.cold} starts)...", flush=True)
            for i, item in enumerate(cold_files, 1):
                press_item("cold", item, i, "SpawnProbe", False, 1800, save_pic=(i == 1))
                if i % 5 == 0 or i == len(cold_files):
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                                     f"cold {i}/{args.cold}")

            print(f"\n[Phase 5] SpawnProbe warm ({args.warm} starts)...", flush=True)
            kill_and_wait("SpawnProbe")
            press_item("warm_setup", warm_files[0], 0, None, False, 1800)
            for i, item in enumerate(warm_files[1:], 1):
                press_item("warm", item, i, None, False, 1500, save_pic=(i == 1))
                if i % 5 == 0 or i == len(warm_files) - 1:
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                                     f"warm {i}/{args.warm}")
            kill_and_wait("SpawnProbe")

            # 4. SpawnEarly: very first + purged cold + unpurged cold + warm.
            print("\n[Phase 6] SpawnEarly very first + purged cold + cold + warm...", flush=True)
            press_item("early_first", early_first_file, 1, "SpawnEarly", True, 3500, save_pic=True)
            for i, item in enumerate(early_cold_purged_files, 1):
                press_item("early_cold_purged", item, i, "SpawnEarly", True, 2500, save_pic=(i == 1))
                if i % 4 == 0 or i == len(early_cold_purged_files):
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                                     f"early_cold_purged {i}/{args.purged_cold}")

            for i, item in enumerate(early_cold_files, 1):
                press_item("early_cold", item, i, "SpawnEarly", False, 1800, save_pic=(i == 1))
                if i % 5 == 0 or i == len(early_cold_files):
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                                     f"early_cold {i}/{args.cold}")

            kill_and_wait("SpawnEarly")
            press_item("early_warm_setup", early_warm_files[0], 0, None, False, 1800)
            time.sleep(0.25)
            for i, item in enumerate(early_warm_files[1:], 1):
                press_item("early_warm", item, i, None, False, 1500, save_pic=(i == 1))
                time.sleep(0.15)
                if i % 5 == 0 or i == len(early_warm_files) - 1:
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, "", pgrep_exact("simplemd-blood"),
                                     f"early_warm {i}/{args.warm}")
            kill_and_wait("SpawnEarly")

        # 5. FallbackProbe (pkg/markdown linked directly into .appex): ALWAYS runs!
        if Path("/Applications/SimpleMD.app/Contents/PlugIns/FallbackProbe.appex").exists():
            print("\n[Phase 7] FallbackProbe (pkg/markdown linked in): very first + purged cold + cold + warm...", flush=True)
            press_item("fb_first", fb_first_file, 1, "FallbackProbe", True, 3500, save_pic=True)
            for i, item in enumerate(fb_cold_purged_files, 1):
                press_item("fb_cold_purged", item, i, "FallbackProbe", True, 2500, save_pic=(i == 1))
                if i % 4 == 0 or i == len(fb_cold_purged_files):
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, refusal_log, pgrep_exact("simplemd-blood"),
                                     f"fb_cold_purged {i}/{args.purged_cold}")

            for i, item in enumerate(fb_cold_files, 1):
                press_item("fb_cold", item, i, "FallbackProbe", False, 1800, save_pic=(i == 1))
                if i % 5 == 0 or i == len(fb_cold_files):
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, refusal_log, pgrep_exact("simplemd-blood"),
                                     f"fb_cold {i}/{args.cold}")

            kill_and_wait("FallbackProbe")
            press_item("fb_warm_setup", fb_warm_files[0], 0, None, False, 1800)
            for i, item in enumerate(fb_warm_files[1:], 1):
                press_item("fb_warm", item, i, None, False, 1500, save_pic=(i == 1))
                if i % 5 == 0 or i == len(fb_warm_files) - 1:
                    probe_logs = harvest_probe_logs(run_start_str)
                    write_checkpoint(out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
                                     probe_logs, finder_presses, fallback, thin_delta, refusal_log, pgrep_exact("simplemd-blood"),
                                     f"fb_warm {i}/{args.warm}")
            kill_and_wait("FallbackProbe")

        time.sleep(0.4)
        lingering = pgrep_exact("simplemd-blood")
        probe_logs = harvest_probe_logs(run_start_str)
        if not refusal_log:
            (out_dir / "sandbox-log.txt").write_text(capture_refusal_logs(run_start_str), encoding="utf-8")

        write_checkpoint(
            out_dir, args.mac, env_info, verdict, selftest_rows, control, sandbox_summary,
            probe_logs, finder_presses, fallback, thin_delta, refusal_log, lingering,
            f"completed (purged={args.purged_cold}, cold={args.cold}, warm={args.warm})",
        )
        print("\n" + (out_dir / "summary.md").read_text(encoding="utf-8"), flush=True)
    finally:
        loopback.close()


if __name__ == "__main__":
    main()
