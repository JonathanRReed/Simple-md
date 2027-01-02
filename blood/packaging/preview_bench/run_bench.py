"""Measure Finder Quick Look preview latency on GitHub-hosted macOS runners.

Refuses to run anywhere outside GitHub-hosted macOS runners.
Compares:
  - .txt (macOS built-in plain text preview)
  - .md with SimpleMD 0.5.0 (public release download)
  - Tiny Objective-C extensions for every Quick Look preview API macOS offers
  - Matching Swift extensions for the fastest Objective-C APIs on the same Mac
"""

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import plistlib
import random
import re
import shutil
import statistics
import subprocess as sp
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from variants import (
    ALL_VARIANTS,
    BY_KEY,
    ENTITLEMENTS_PLIST,
    OBJC_VARIANTS,
    SWIFT_VARIANTS,
    Variant,
    extension_info_plist,
    host_info_plist,
    make_note_1582,
    make_placeholder_1582,
    objc_frameworks,
    objc_source,
    swift_source,
)

LSREGISTER = (
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/"
    "LaunchServices.framework/Support/lsregister"
)


def is_hosted_github_mac() -> bool:
    return (
        sys.platform == "darwin"
        and os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
    )


def require_hosted_mac() -> None:
    if not is_hosted_github_mac():
        raise SystemExit(
            "run_bench.py refuses to run outside GitHub-hosted macOS runners."
        )


def run(
    *args: Any,
    check: bool = True,
    timeout: int = 120,
    env: Optional[Dict[str, str]] = None,
) -> sp.CompletedProcess:
    proc = sp.run(
        [str(a) for a in args],
        capture_output=True,
        text=True,
        timeout=timeout,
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
    pids = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.isdigit():
            pids.append(int(line))
    return pids


def kill_and_wait(name: str, timeout: float = 4.0) -> None:
    run("pkill", "-9", "-x", name, check=False, timeout=10)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not pgrep_exact(name):
            return
        time.sleep(0.05)


def compile_ql_press(src_dir: Path, out_bin: Path) -> None:
    run(
        "xcrun",
        "clang",
        "-O2",
        "-fobjc-arc",
        "-mmacosx-version-min=15.0",
        "-framework",
        "Cocoa",
        "-framework",
        "CoreMedia",
        "-framework",
        "CoreVideo",
        "-framework",
        "QuartzCore",
        "-framework",
        "ScreenCaptureKit",
        "-framework",
        "UniformTypeIdentifiers",
        "-framework",
        "Vision",
        src_dir / "ql_press.m",
        "-o",
        out_bin,
        timeout=120,
    )


def install_old_app(downloads_dir: Path, temp_dir: Path) -> None:
    dmg = downloads_dir / "SimpleMD-0.5.0-mac-arm64.dmg"
    if not dmg.exists():
        raise FileNotFoundError(f"Missing {dmg}")
    mount = temp_dir / "old-dmg"
    mount.mkdir(parents=True, exist_ok=True)
    dest = Path("/Applications/SimpleMD 0.5.app")
    if dest.exists():
        shutil.rmtree(dest)
    run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, dmg, timeout=120)
    try:
        run("ditto", mount / "SimpleMD.app", dest, timeout=120)
    finally:
        run("hdiutil", "detach", mount, check=False, timeout=60)
    run("xattr", "-r", "-d", "com.apple.quarantine", dest, check=False, timeout=30)
    run(LSREGISTER, "-f", dest, timeout=60)
    appex = dest / "Contents/PlugIns/SimpleMDQLPreview.appex"
    run("pluginkit", "-a", appex, timeout=30)
    run("pluginkit", "-e", "use", "-i", "com.jonathanreed.simplemd.preview", timeout=30)


def build_bench_host_app(temp_dir: Path) -> Dict[str, Any]:
    """Build /Applications/PreviewBench.app with all 14 tiny extensions (ad-hoc signed)."""
    app = Path("/Applications/PreviewBench.app")
    if app.exists():
        shutil.rmtree(app)
    (app / "Contents/MacOS").mkdir(parents=True)
    (app / "Contents/PlugIns").mkdir(parents=True)

    src_root = temp_dir / "ext-src"
    src_root.mkdir(parents=True, exist_ok=True)
    swift_cache = temp_dir / "swift-cache"
    swift_cache.mkdir(parents=True, exist_ok=True)

    host_c = src_root / "host.c"
    host_c.write_text("int main(void) { return 0; }\n", encoding="utf-8")
    run(
        "xcrun",
        "clang",
        "-O2",
        "-target",
        "arm64-apple-macos13.0",
        host_c,
        "-o",
        app / "Contents/MacOS/PreviewBench",
        timeout=60,
    )

    custom_variants = OBJC_VARIANTS + SWIFT_VARIANTS
    (app / "Contents/Info.plist").write_bytes(host_info_plist(custom_variants))
    run("plutil", "-lint", "-s", app / "Contents/Info.plist", timeout=15)

    ent_file = src_root / "preview.entitlements"
    ent_file.write_bytes(ENTITLEMENTS_PLIST)
    run("plutil", "-lint", "-s", ent_file, timeout=15)

    sizes: Dict[str, Any] = {}
    for v in custom_variants:
        assert v.exec_name and v.bundle_id
        appex = app / "Contents/PlugIns" / f"{v.exec_name}.appex"
        contents = appex / "Contents"
        (contents / "MacOS").mkdir(parents=True)
        (contents / "Info.plist").write_bytes(extension_info_plist(v))
        run("plutil", "-lint", "-s", contents / "Info.plist", timeout=15)
        exe = contents / "MacOS" / v.exec_name

        if v.lang == "objc":
            src = src_root / f"{v.exec_name}.m"
            src.write_text(objc_source(v), encoding="utf-8")
            cmd = [
                "xcrun",
                "clang",
                "-O2",
                "-fobjc-arc",
                "-target",
                "arm64-apple-macos13.0",
                "-fapplication-extension",
                "-e",
                "_NSExtensionMain",
            ]
            for fw in objc_frameworks(v):
                cmd += ["-framework", fw]
            cmd += [str(src), "-o", str(exe)]
            run(*cmd, timeout=90)
        else:
            src = src_root / f"{v.exec_name}.swift"
            src.write_text(swift_source(v), encoding="utf-8")
            run(
                "xcrun",
                "swiftc",
                "-O",
                "-target",
                "arm64-apple-macos13.0",
                "-module-cache-path",
                swift_cache,
                "-parse-as-library",
                "-application-extension",
                "-module-name",
                v.exec_name,
                "-Xlinker",
                "-e",
                "-Xlinker",
                "_NSExtensionMain",
                src,
                "-o",
                exe,
                timeout=120,
            )

        run("strip", "-x", exe, check=False, timeout=15)
        run(
            "codesign",
            "--force",
            "--sign",
            "-",
            "--entitlements",
            ent_file,
            "--generate-entitlement-der",
            appex,
            timeout=30,
        )
        otool = run("otool", "-L", exe, timeout=15).stdout.splitlines()[1:]
        libs = [line.strip().split(" ")[0] for line in otool if line.strip()]
        sizes[v.key] = {
            "binary_bytes": exe.stat().st_size,
            "linked_libs_count": len(libs),
            "swift_libs_count": sum(1 for lib in libs if "libswift" in lib),
            "links_appkit": any("AppKit.framework" in lib for lib in libs),
            "links_pdfkit": any("PDFKit.framework" in lib for lib in libs),
            "libs": libs,
        }

    run("codesign", "--force", "--sign", "-", app, timeout=30)
    run("codesign", "--verify", "--deep", "--strict", app, timeout=30)

    run(LSREGISTER, "-f", app, timeout=60)
    for v in custom_variants:
        assert v.exec_name and v.bundle_id
        appex = app / "Contents/PlugIns" / f"{v.exec_name}.appex"
        run("pluginkit", "-a", appex, timeout=30)
        run("pluginkit", "-e", "use", "-i", v.bundle_id, timeout=30)

    run("qlmanage", "-r", check=False, timeout=30)
    run("qlmanage", "-r", "cache", check=False, timeout=30)
    time.sleep(2.0)
    return sizes


def create_notes(notes_dir: Path) -> Dict[str, Tuple[Path, Path]]:
    if notes_dir.exists():
        shutil.rmtree(notes_dir)
    notes_dir.mkdir(parents=True)
    paths: Dict[str, Tuple[Path, Path]] = {}
    for v in ALL_VARIANTS:
        p1 = notes_dir / f"sample-a.{v.ext}"
        p2 = notes_dir / f"sample-b.{v.ext}"
        if v.lang in ("system", "old"):
            p1.write_text(make_note_1582("Alpha"), encoding="utf-8")
            p2.write_text(make_note_1582("Bravo"), encoding="utf-8")
        else:
            p1.write_text(make_placeholder_1582(v.key, "a"), encoding="utf-8")
            p2.write_text(make_placeholder_1582(v.key, "b"), encoding="utf-8")
        paths[v.key] = (p1, p2)
    return paths


def verify_uttypes(ql_press: Path, note_paths: Dict[str, Tuple[Path, Path]]) -> Dict[str, Any]:
    report: Dict[str, Any] = {}
    for v in ALL_VARIANTS:
        p1 = note_paths[v.key][0]
        proc = run(ql_press, "--uttype", p1, check=False, timeout=15)
        info = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
        report[v.key] = {
            "expected": v.uti,
            "actual": info.get("uttype"),
            "conforms_plain_text": info.get("conforms_plain_text"),
            "match": info.get("uttype") == v.uti,
        }
    return report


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
    set bounds of front Finder window to {{40, 60, 520, 440}}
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
        set bounds of front Finder window to {{40, 60, 520, 440}}
    end if
    select (POSIX file {json.dumps(str(path))} as alias)
end tell
"""
    run("osascript", "-e", script, timeout=20)
    time.sleep(0.15)


def wall_log_time(offset_sec: float = 0.0) -> str:
    dt = datetime.now().astimezone() + timedelta(seconds=offset_sec)
    return dt.strftime("%Y-%m-%d %H:%M:%S%z")


def collect_unified_logs(start_str: str, end_str: str, save_path: Path) -> List[Dict[str, Any]]:
    predicate = (
        'subsystem == "com.jonathanrreed.qlbench" '
        'OR subsystem == "com.jonathanreed.simplemd.quicklook" '
        'OR subsystem == "com.apple.quicklook" '
        'OR process == "QuickLookUIService" '
        'OR process == "SimpleMDQLPreview" '
        'OR process CONTAINS "WebContent"'
    )
    proc = run(
        "/usr/bin/log",
        "show",
        "--style",
        "ndjson",
        "--info",
        "--start",
        start_str,
        "--end",
        end_str,
        "--predicate",
        predicate,
        check=False,
        timeout=180,
    )
    events: List[Dict[str, Any]] = []
    with save_path.open("w", encoding="utf-8") as fh:
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line or not line.startswith("{"):
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "eventMessage" not in rec:
                continue
            keep = {
                "timestamp": rec.get("timestamp"),
                "machTimestamp": rec.get("machTimestamp"),
                "subsystem": rec.get("subsystem", ""),
                "category": rec.get("category", ""),
                "processID": rec.get("processID"),
                "process": Path(rec.get("processImagePath", "")).name,
                "eventMessage": rec.get("eventMessage", ""),
            }
            events.append(keep)
            fh.write(json.dumps(keep) + "\n")
    return events


_KV_RE = re.compile(r"([a-zA-Z0-9_]+)=([^\s]+)")


def parse_kv(msg: str) -> Dict[str, str]:
    return {m.group(1): m.group(2) for m in _KV_RE.finditer(msg)}


def attach_log_splits(
    presses: List[Dict[str, Any]],
    events: List[Dict[str, Any]],
    mach_numer: int,
    mach_denom: int,
) -> None:
    """Align unified log events with each press on the shared CLOCK_UPTIME_RAW timeline."""
    scale = (mach_numer / mach_denom) / 1e6

    # Calibrate machTimestamp -> CLOCK_UPTIME_RAW ms using our harness's bench_press anchors.
    deltas: List[float] = []
    for ev in events:
        if ev.get("subsystem") == "com.jonathanrreed.qlbench" and ev.get("category") == "harness":
            msg = ev.get("eventMessage", "")
            if msg.startswith("bench_press "):
                kv = parse_kv(msg)
                if "t0_ms" in kv and ev.get("machTimestamp"):
                    deltas.append(float(kv["t0_ms"]) - ev["machTimestamp"] * scale)
    clock_delta = statistics.median(deltas) if deltas else 0.0

    def ev_uptime(ev: Dict[str, Any]) -> Optional[float]:
        mt = ev.get("machTimestamp")
        if mt is None:
            return None
        return mt * scale + clock_delta

    for p in presses:
        t0 = p.get("t0_uptime_ms")
        if t0 is None:
            continue
        variant = p["variant"]
        cap = p.get("capture_ms", 3000)
        lo = t0 - 30.0
        hi = t0 + cap + 500.0
        split: Dict[str, Any] = {}

        ql_times: List[float] = []
        webkit_pids = set()
        webkit_times: List[float] = []

        for ev in events:
            ut = ev_uptime(ev)
            if ut is None or ut < lo or ut > hi:
                continue
            sub = ev.get("subsystem", "")
            cat = ev.get("category", "")
            proc_name = ev.get("process", "")
            msg = ev.get("eventMessage", "")

            if sub == "com.apple.quicklook" or proc_name == "QuickLookUIService":
                if ut >= t0 - 5.0:
                    ql_times.append(ut - t0)

            if "WebContent" in proc_name and ut >= t0 - 5.0:
                webkit_times.append(ut - t0)
                if ev.get("processID"):
                    webkit_pids.add(ev["processID"])

            if sub == "com.jonathanrreed.qlbench" and cat == variant:
                kv = parse_kv(msg)
                if msg.startswith("bench_ctor ") and "uptime_ms" in kv:
                    ctor_u = float(kv["uptime_ms"])
                    if ctor_u >= t0 - 20.0:
                        split.setdefault("ctor_ms", ctor_u - t0)
                        if "pid" in kv:
                            split["ext_pid"] = int(kv["pid"])
                elif msg.startswith("bench_init ") and "uptime_ms" in kv:
                    init_u = float(kv["uptime_ms"])
                    if init_u >= t0 - 20.0:
                        split.setdefault("init_ms", init_u - t0)
                        if "since_ctor_ms" in kv:
                            split.setdefault("ctor_to_init_ms", float(kv["since_ctor_ms"]))
                        if "pid" in kv:
                            split["ext_pid"] = int(kv["pid"])
                elif msg.startswith("bench_req ") and "uptime_ms" in kv:
                    req_u = float(kv["uptime_ms"])
                    if req_u >= t0 - 20.0:
                        split.setdefault("req_ms", req_u - t0)
                        if "pid" in kv:
                            split["ext_pid"] = int(kv["pid"])
                elif msg.startswith("bench_block_done ") and "uptime_ms" in kv:
                    done_u = float(kv["uptime_ms"])
                    if done_u >= t0 - 20.0:
                        split.setdefault("block_done_ms", done_u - t0)
                        if "start_ms" in kv:
                            split.setdefault("block_start_ms", float(kv["start_ms"]) - t0)
                        if "draw_ms" in kv:
                            split.setdefault("draw_ms", float(kv["draw_ms"]))
                        if "bytes" in kv:
                            split.setdefault("reply_bytes", int(kv["bytes"]))
                        if "pid" in kv:
                            split["ext_pid"] = int(kv["pid"])

            elif variant == "old-0.5.0" and sub == "com.jonathanreed.simplemd.quicklook":
                kv = parse_kv(msg)
                if msg.startswith("Provider initialized ") and ut >= t0 - 20.0:
                    split.setdefault("init_ms", ut - t0)
                    if "pid" in kv:
                        split["ext_pid"] = int(kv["pid"])
                elif msg.startswith("Preview preparing ") and ut >= t0 - 20.0:
                    split.setdefault("req_ms", ut - t0)
                    if "pid" in kv:
                        split["ext_pid"] = int(kv["pid"])
                elif msg.startswith("Renderer initialized ") and ut >= t0 - 20.0:
                    c_ms = float(kv.get("context_ms", "0"))
                    r_ms = float(kv.get("bundle_read_ms", "0"))
                    e_ms = float(kv.get("bundle_eval_ms", "0"))
                    split.setdefault("old_renderer_init_ms", c_ms + r_ms + e_ms)
                elif msg.startswith("Renderer rendered ") and ut >= t0 - 20.0:
                    if "render_ms" in kv:
                        split.setdefault("draw_ms", float(kv["render_ms"]))
                elif msg.startswith("Preview ready ") and ut >= t0 - 20.0:
                    split.setdefault("block_done_ms", ut - t0)
                    if "elapsed_ms" in kv:
                        split.setdefault("old_elapsed_ms", float(kv["elapsed_ms"]))
                    if "html_bytes" in kv:
                        split.setdefault("reply_bytes", int(kv["html_bytes"]))

        if ql_times:
            split["ql_first_log_ms"] = min(ql_times)
            split["ql_log_count"] = len(ql_times)
        if webkit_times:
            split["webkit_first_log_ms"] = min(webkit_times)
            split["webkit_log_count"] = len(webkit_times)
            split["webkit_pids"] = sorted(webkit_pids)
        if p.get("outcome") == "ok" and "block_done_ms" in split:
            split["after_reply_ms"] = p["word_ms"] - split["block_done_ms"]
        p["log_split"] = split


def run_phase(
    phase_name: str,
    variant_keys: List[str],
    rounds: int,
    seed: int,
    ql_press: Path,
    notes_dir: Path,
    note_paths: Dict[str, Tuple[Path, Path]],
    pics_dir: Path,
    out_dir: Path,
    mach_numer: int,
    mach_denom: int,
) -> List[Dict[str, Any]]:
    rng = random.Random(seed)
    presses: List[Dict[str, Any]] = []
    fail_pics: Dict[str, int] = {}
    phase_start = wall_log_time(-2.0)

    for r in range(1, rounds + 1):
        order = list(variant_keys)
        rng.shuffle(order)
        print(f"[{phase_name}] round {r}/{rounds}: {', '.join(order)}", flush=True)
        for key in order:
            v = BY_KEY[key]
            p1, p2 = note_paths[key]
            pair_rows: List[Dict[str, Any]] = []
            for press_num, target_path in ((1, p1), (2, p2)):
                select_in_finder(notes_dir, target_path)
                spawned_on_select = False
                warm_pids_before: List[int] = []
                if v.exec_name:
                    existing = pgrep_exact(v.exec_name)
                    if press_num == 1:
                        spawned_on_select = bool(existing)
                        if existing:
                            kill_and_wait(v.exec_name)
                        time.sleep(0.10)
                    else:
                        warm_pids_before = existing

                cmd = [
                    str(ql_press),
                    "--press",
                    "--variant",
                    key,
                    "--press-num",
                    str(press_num),
                    "--capture-ms",
                    str(v.capture_ms),
                ]
                if v.lang in ("objc", "swift"):
                    cmd += ["--require-tag", key]
                save_last = None
                if r == 1:
                    save_last = pics_dir / f"{phase_name}-{key}-p{press_num}.png"
                elif fail_pics.get(key, 0) < 2:
                    save_last = pics_dir / f"fail-{phase_name}-{key}-r{r}-p{press_num}.png"
                if save_last is not None:
                    cmd += ["--save-last", str(save_last)]

                proc = run(*cmd, check=False, timeout=90)
                line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "{}"
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    row = {"outcome": "bad_json", "raw": line[:300], "stderr": proc.stderr[-300:]}
                if save_last is not None and r > 1:
                    if row.get("outcome") == "ok":
                        save_last.unlink(missing_ok=True)
                    else:
                        fail_pics[key] = fail_pics.get(key, 0) + 1
                row.update(
                    phase=phase_name,
                    round=r,
                    variant=key,
                    lang=v.lang,
                    api=v.api,
                    press=press_num,
                    file=target_path.name,
                    capture_ms=v.capture_ms,
                    spawned_on_select=spawned_on_select,
                    warm_pids_before=warm_pids_before,
                    load_avg=round(os.getloadavg()[0], 2),
                )
                presses.append(row)
                pair_rows.append(row)

                word = row.get("word_ms")
                panel = row.get("panel_ms")
                print(
                    f"  {key:18s} r{r:02d} p{press_num}: {row.get('outcome'):8s} "
                    f"word={f'{word:.1f}ms' if isinstance(word, (int, float)) else '-':>9s} "
                    f"panel={f'{panel:.1f}ms' if isinstance(panel, (int, float)) else '-':>8s} "
                    f"tag={row.get('tag_matched', '-')}",
                    flush=True,
                )
                if press_num == 1:
                    time.sleep(0.20)
                else:
                    time.sleep(0.30)

            # Kill any leftover extension after the pair so the next variant has a clean baseline.
            if v.exec_name:
                kill_and_wait(v.exec_name)

    phase_end = wall_log_time(2.0)
    time.sleep(1.5)
    events = collect_unified_logs(phase_start, phase_end, out_dir / f"logs-{phase_name}.jsonl")
    attach_log_splits(presses, events, mach_numer, mach_denom)

    # Mark PID reuse between press 1 and press 2 in each (round, variant) pair.
    by_pair: Dict[Tuple[int, str], Dict[int, Dict[str, Any]]] = {}
    for p in presses:
        by_pair.setdefault((p["round"], p["variant"]), {})[p["press"]] = p
    for pair in by_pair.values():
        p1_row, p2_row = pair.get(1), pair.get(2)
        if p1_row and p2_row:
            pid1 = p1_row.get("log_split", {}).get("ext_pid")
            pid2 = p2_row.get("log_split", {}).get("ext_pid")
            if pid1 and pid2:
                p2_row["log_split"]["reused_pid"] = pid1 == pid2

    return presses


def stats_of(values: List[float]) -> Optional[Dict[str, float]]:
    if not values:
        return None
    s = sorted(values)
    return {
        "n": len(s),
        "median": round(statistics.median(s), 1),
        "min": round(s[0], 1),
        "max": round(s[-1], 1),
    }


def summarize_phase(presses: List[Dict[str, Any]], order: List[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key in order:
        out[key] = {}
        for press_num in (1, 2):
            rows = [p for p in presses if p["variant"] == key and p["press"] == press_num]
            ok_rows = [p for p in rows if p.get("outcome") == "ok" and isinstance(p.get("word_ms"), (int, float))]

            def split_vals(field: str) -> List[float]:
                vals = []
                for r in ok_rows:
                    v = r.get("log_split", {}).get(field)
                    if isinstance(v, (int, float)):
                        vals.append(float(v))
                return vals

            reused = [
                r["log_split"]["reused_pid"]
                for r in ok_rows
                if "reused_pid" in r.get("log_split", {})
            ]
            tag_ok = [r["tag_matched"] for r in ok_rows if "tag_matched" in r]

            out[key][f"p{press_num}"] = {
                "total": len(rows),
                "ok": len(ok_rows),
                "tag_ok": sum(1 for t in tag_ok if t) if tag_ok else None,
                "word_ms": stats_of([float(r["word_ms"]) for r in ok_rows]),
                "panel_ms": stats_of([float(r["panel_ms"]) for r in ok_rows if isinstance(r.get("panel_ms"), (int, float))]),
                "first_change_ms": stats_of([float(r["first_change_ms"]) for r in ok_rows if isinstance(r.get("first_change_ms"), (int, float))]),
                "ctor_ms": stats_of(split_vals("ctor_ms")),
                "init_ms": stats_of(split_vals("init_ms")),
                "req_ms": stats_of(split_vals("req_ms")),
                "draw_ms": stats_of(split_vals("draw_ms")),
                "old_renderer_init_ms": stats_of(split_vals("old_renderer_init_ms")),
                "block_done_ms": stats_of(split_vals("block_done_ms")),
                "after_reply_ms": stats_of(split_vals("after_reply_ms")),
                "reused_pid_rate": (
                    f"{sum(1 for x in reused if x)}/{len(reused)}" if reused else None
                ),
            }
    return out


def pick_phase2_variants(phase1_summary: Dict[str, Any]) -> List[str]:
    """Select the fastest Objective-C APIs to compare head-to-head against Swift."""
    ranked: List[Tuple[float, float, str]] = []
    for v in OBJC_VARIANTS:
        s = phase1_summary.get(v.key, {})
        p1 = (s.get("p1") or {}).get("word_ms")
        p2 = (s.get("p2") or {}).get("word_ms")
        if p1 and p1["n"] >= 3:
            ranked.append((p1["median"], p2["median"] if p2 else 9999.0, v.api))
    ranked.sort()

    chosen_apis: List[str] = []
    if ranked:
        # Overall fastest Obj-C API.
        chosen_apis.append(ranked[0][2])
        # Top two formatted (non-plain-text) Obj-C APIs.
        for _, _, api in ranked:
            if api != "text" and api not in chosen_apis:
                chosen_apis.append(api)
            if sum(1 for a in chosen_apis if a != "text") >= 2:
                break
    else:
        chosen_apis = ["rtf", "pdf-data", "view"]

    phase2 = ["txt"]
    for api in chosen_apis:
        phase2.append(f"objc-{api}")
        phase2.append(f"swift-{api}")
    return phase2


def fmt_stat(st: Optional[Dict[str, float]]) -> str:
    if not st:
        return "-"
    return f"{st['median']:.0f} ({st['min']:.0f}-{st['max']:.0f})"


def fmt_med(st: Optional[Dict[str, float]]) -> str:
    if not st:
        return "-"
    return f"{st['median']:.0f}"


def render_markdown(
    mac_id: str,
    env_info: Dict[str, Any],
    phase1_order: List[str],
    phase1_summary: Dict[str, Any],
    phase2_order: List[str],
    phase2_summary: Dict[str, Any],
    sizes: Dict[str, Any],
) -> str:
    lines = [
        f"# Finder Preview Benchmark — Mac {mac_id}",
        "",
        f"Display: {env_info.get('screen_width_pt')}x{env_info.get('screen_height_pt')} "
        f"@{env_info.get('scale')}x ({env_info.get('hz')} Hz), "
        f"CPU count: {os.cpu_count()}, macOS: {env_info.get('macos_version')}",
        "",
        "All times in ms (median, min-max across 10 interleaved rounds on this Mac).",
        "",
        "## Phase 1: .txt vs 0.5.0 vs Objective-C Quick Look APIs",
        "",
        "| Variant | Press 1 word (ms) | Press 2 word (ms) | P1 ok | P2 ok | P1 req | P1 draw | P1 after | P2 req | P2 draw | P2 after | P2 PID reuse |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key in phase1_order:
        s1 = phase1_summary[key]["p1"]
        s2 = phase1_summary[key]["p2"]
        lines.append(
            f"| `{key}` | {fmt_stat(s1['word_ms'])} | {fmt_stat(s2['word_ms'])} | "
            f"{s1['ok']}/{s1['total']} | {s2['ok']}/{s2['total']} | "
            f"{fmt_med(s1['req_ms'])} | {fmt_med(s1['draw_ms'])} | {fmt_med(s1['after_reply_ms'])} | "
            f"{fmt_med(s2['req_ms'])} | {fmt_med(s2['draw_ms'])} | {fmt_med(s2['after_reply_ms'])} | "
            f"{s2['reused_pid_rate'] or '-'} |"
        )

    old1 = phase1_summary.get("old-0.5.0", {}).get("p1", {})
    old2 = phase1_summary.get("old-0.5.0", {}).get("p2", {})
    if old1.get("old_renderer_init_ms") or old2.get("old_renderer_init_ms"):
        lines += [
            "",
            "SimpleMD 0.5.0 log split (medians): "
            f"P1 init={fmt_med(old1.get('init_ms'))}ms, req={fmt_med(old1.get('req_ms'))}ms, "
            f"js_init={fmt_med(old1.get('old_renderer_init_ms'))}ms, render={fmt_med(old1.get('draw_ms'))}ms, "
            f"after_reply={fmt_med(old1.get('after_reply_ms'))}ms | "
            f"P2 req={fmt_med(old2.get('req_ms'))}ms, js_init={fmt_med(old2.get('old_renderer_init_ms'))}ms, "
            f"render={fmt_med(old2.get('draw_ms'))}ms, after_reply={fmt_med(old2.get('after_reply_ms'))}ms",
        ]

    lines += [
        "",
        "## Phase 2: Objective-C vs Swift (same Mac, interleaved)",
        "",
        "| Variant | Press 1 word (ms) | Press 2 word (ms) | P1 ok | P2 ok | P1 ctor | P1 init | P1 req | P1 draw | P1 after | P2 req | P2 after | Binary KB | Swift libs |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key in phase2_order:
        s1 = phase2_summary[key]["p1"]
        s2 = phase2_summary[key]["p2"]
        sz = sizes.get(key)
        kb = f"{sz['binary_bytes']/1024:.1f}" if sz else "-"
        sw = str(sz["swift_libs_count"]) if sz else "-"
        lines.append(
            f"| `{key}` | {fmt_stat(s1['word_ms'])} | {fmt_stat(s2['word_ms'])} | "
            f"{s1['ok']}/{s1['total']} | {s2['ok']}/{s2['total']} | "
            f"{fmt_med(s1['ctor_ms'])} | {fmt_med(s1['init_ms'])} | {fmt_med(s1['req_ms'])} | "
            f"{fmt_med(s1['draw_ms'])} | {fmt_med(s1['after_reply_ms'])} | "
            f"{fmt_med(s2['req_ms'])} | {fmt_med(s2['after_reply_ms'])} | {kb} | {sw} |"
        )

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    require_hosted_mac()
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mac", default="1")
    parser.add_argument("--rounds", type=int, default=10)
    args = parser.parse_args()

    out_dir = args.out.resolve()
    pics_dir = out_dir / "pictures"
    out_dir.mkdir(parents=True, exist_ok=True)
    pics_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = Path(os.environ.get("RUNNER_TEMP", "/tmp")).resolve() / "preview-bench"
    temp_dir.mkdir(parents=True, exist_ok=True)
    downloads_dir = Path(os.environ.get("DOWNLOADS", "downloads")).resolve()
    src_dir = Path(__file__).resolve().parent

    ql_press = temp_dir / "ql_press"
    print("Compiling ql_press...", flush=True)
    compile_ql_press(src_dir, ql_press)
    env_info = json.loads(run(ql_press, "--check", timeout=30).stdout.strip())
    env_info["macos_version"] = run("sw_vers", "-productVersion", timeout=15).stdout.strip()
    print("Environment:", json.dumps(env_info), flush=True)
    mach_numer = int(env_info["mach_numer"])
    mach_denom = int(env_info["mach_denom"])

    print("Installing SimpleMD 0.5.0...", flush=True)
    install_old_app(downloads_dir, temp_dir)

    print("Building PreviewBench.app with 14 extensions...", flush=True)
    sizes = build_bench_host_app(temp_dir)
    (out_dir / "sizes.json").write_text(json.dumps(sizes, indent=2), encoding="utf-8")

    notes_dir = Path.home() / "PreviewBenchNotes"
    note_paths = create_notes(notes_dir)

    uttypes = verify_uttypes(ql_press, note_paths)
    (out_dir / "uttypes.json").write_text(json.dumps(uttypes, indent=2), encoding="utf-8")
    mismatches = {k: v for k, v in uttypes.items() if not v["match"]}
    if mismatches:
        print("WARNING: UTI mismatches:", json.dumps(mismatches), flush=True)

    plugins_txt = run("pluginkit", "-m", "-v", "-p", "com.apple.quicklook.preview", check=False, timeout=20).stdout
    (out_dir / "pluginkit.txt").write_text(plugins_txt, encoding="utf-8")
    print("Registered Quick Look preview extensions:\n" + plugins_txt, flush=True)

    print("Preparing Finder...", flush=True)
    prepare_finder(notes_dir)

    # One uncounted warmup press on .txt to ensure Finder + QuickLookUIService are awake.
    select_in_finder(notes_dir, note_paths["txt"][0])
    warm = run(
        ql_press,
        "--press",
        "--variant",
        "warmup-txt",
        "--press-num",
        "0",
        "--capture-ms",
        "3000",
        "--save-last",
        pics_dir / "warmup-txt.png",
        check=False,
        timeout=90,
    )
    print("Warmup result:", warm.stdout.strip(), flush=True)
    time.sleep(0.5)

    phase1_order = ["txt", "old-0.5.0"] + [v.key for v in OBJC_VARIANTS]
    seed_base = int(args.mac) * 1000 if args.mac.isdigit() else 1000

    phase1_presses = run_phase(
        "phase1",
        phase1_order,
        args.rounds,
        seed_base + 1,
        ql_press,
        notes_dir,
        note_paths,
        pics_dir,
        out_dir,
        mach_numer,
        mach_denom,
    )
    phase1_summary = summarize_phase(phase1_presses, phase1_order)

    phase2_order = pick_phase2_variants(phase1_summary)
    print("Phase 2 selected variants:", phase2_order, flush=True)
    phase2_presses = run_phase(
        "phase2",
        phase2_order,
        args.rounds,
        seed_base + 2,
        ql_press,
        notes_dir,
        note_paths,
        pics_dir,
        out_dir,
        mach_numer,
        mach_denom,
    )
    phase2_summary = summarize_phase(phase2_presses, phase2_order)

    raw = {
        "mac": args.mac,
        "env": env_info,
        "uttypes": uttypes,
        "phase1_order": phase1_order,
        "phase2_order": phase2_order,
        "phase1": phase1_presses,
        "phase2": phase2_presses,
    }
    summary = {
        "mac": args.mac,
        "env": env_info,
        "phase1_order": phase1_order,
        "phase1": phase1_summary,
        "phase2_order": phase2_order,
        "phase2": phase2_summary,
    }
    (out_dir / "raw.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = render_markdown(
        args.mac, env_info, phase1_order, phase1_summary, phase2_order, phase2_summary, sizes
    )
    (out_dir / "summary.md").write_text(md, encoding="utf-8")
    print("\n" + md, flush=True)


if __name__ == "__main__":
    main()
