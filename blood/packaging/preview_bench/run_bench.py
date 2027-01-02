"""Step 3 GitHub-hosted Finder preview & thumbnail proof benchmark.

Refuses to run anywhere outside GitHub-hosted macOS runners.
Measures the finished BloodPreview extension inside SimpleMD.app next to:
  - plain .txt (macOS built-in)
  - SimpleMD 0.5.0 (on Mac 1, installed beside SimpleMD Blood)
Across three notes:
  - small (~1,582 bytes)
  - long AGENTS.md (blood/AGENTS.md)
  - 5 MB note
Also records:
  - Coexistence behavior when 0.5.0 and SimpleMD Blood are both installed (Mac 1)
  - Light and dark Finder preview screenshots next to SimpleMD Read view (--headless-render)
  - BloodThumbnail.appex cold & warm thumbnail timings
  - Installed, zip, and ULMO .dmg sizes before and after adding extensions
Writes raw.json, summary.json, and summary.md after EVERY round so no data is lost.
"""

import argparse
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import random
import re
import shutil
import statistics
import subprocess as sp
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from variants import make_note_1582

LSREGISTER = (
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/"
    "LaunchServices.framework/Support/lsregister"
)
OURS_ID = "com.jonathanrreed.simplemd-blood.preview"
OURS_THUMB_ID = "com.jonathanrreed.simplemd-blood.thumbnail"
OLD_ID = "com.jonathanreed.simplemd.preview"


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
    plugins = app_path / "Contents/PlugIns"
    if plugins.exists():
        res["preview_bin_bytes"] = (plugins / "BloodPreview.appex/Contents/MacOS/BloodPreview").stat().st_size
        res["thumbnail_bin_bytes"] = (plugins / "BloodThumbnail.appex/Contents/MacOS/BloodThumbnail").stat().st_size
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


def build_and_measure_app(blood_dir: Path, temp_dir: Path) -> Dict[str, Any]:
    env = dict(os.environ, MAC_SLOT_HELD="ci")
    print("Building SimpleMD.app without extensions (size baseline)...", flush=True)
    run("./app/build-app", cwd=blood_dir, env=env, timeout=300)
    app = blood_dir / "build/SimpleMD.app"
    before = package_sizes(app, temp_dir, "before")
    print("Size BEFORE extensions:", json.dumps(before), flush=True)

    print("Building SimpleMD.app --with-extensions...", flush=True)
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

    return {
        "before": before,
        "after": after,
        "delta": {
            "installed_bytes": after["installed_bytes"] - before["installed_bytes"],
            "zip_bytes": after["zip_bytes"] - before["zip_bytes"],
            "dmg_bytes": after["dmg_bytes"] - before["dmg_bytes"],
        },
    }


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
    run("pluginkit", "-a", dest / "Contents/PlugIns/SimpleMDQLPreview.appex", timeout=30)


def select_md_provider(which: str) -> None:
    if which == "ours":
        run("pluginkit", "-e", "ignore", "-i", OLD_ID, check=False, timeout=20)
        run("pluginkit", "-e", "use", "-i", OURS_ID, timeout=20)
    elif which == "old":
        run("pluginkit", "-e", "ignore", "-i", OURS_ID, check=False, timeout=20)
        run("pluginkit", "-e", "use", "-i", OLD_ID, timeout=20)
    kill_and_wait("BloodPreview")
    kill_and_wait("SimpleMDQLPreview")
    time.sleep(0.3)


def make_5mb_note(label: str) -> str:
    lines = [
        "# Plant Diary",
        "",
        f"Opening observation beside the stone pier ({label}).",
        "",
    ]
    size = sum(len(l) + 1 for l in lines)
    day = 1
    while size < 5_000_000:
        chunk = f"## Day {day}\n\nNo change near the stone pier. The leaves face the morning light.\n\n"
        lines.append(chunk)
        size += len(chunk)
        day += 1
    return "\n".join(lines[:4]) + "\n" + "".join(lines[4:])


SHOWCASE_MD = """# Ferry to Birch Island

The boat leaves **North Pier** at eight. Read the [timetable](https://example.invalid/times) before boarding.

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


def create_notes(notes_dir: Path, blood_dir: Path) -> Dict[str, Dict[str, Any]]:
    if notes_dir.exists():
        shutil.rmtree(notes_dir)
    notes_dir.mkdir(parents=True)

    agents_text = (blood_dir / "AGENTS.md").read_text(encoding="utf-8")
    small_a, small_b = make_note_1582("Alpha"), make_note_1582("Bravo")
    big_a, big_b = make_5mb_note("Alpha"), make_5mb_note("Bravo")

    specs = {
        "small": {
            "a": small_a, "b": small_b,
            "expect1": r"Harbor\s+Beacon", "expect2": r"stone\s+pier",
        },
        "agents": {
            "a": agents_text, "b": agents_text + "\n",
            "expect1": r"SimpleMD\s+Blood", "expect2": r"rules\s+for\s+everyone",
        },
        "big5mb": {
            "a": big_a, "b": big_b,
            "expect1": r"Plant\s+Diary", "expect2": r"stone\s+pier",
        },
    }
    created: Dict[str, Dict[str, Any]] = {}
    for kind, spec in specs.items():
        for ext in ("txt", "md"):
            pa = notes_dir / f"{kind}-a.{ext}"
            pb = notes_dir / f"{kind}-b.{ext}"
            pa.write_text(spec["a"], encoding="utf-8")
            pb.write_text(spec["b"], encoding="utf-8")
            created[f"{ext}-{kind}"] = {
                "a": pa, "b": pb,
                "bytes": pa.stat().st_size,
                "expect1": spec["expect1"],
                "expect2": spec["expect2"],
            }
    showcase = notes_dir / "Showcase.md"
    showcase.write_text(SHOWCASE_MD, encoding="utf-8")
    created["showcase"] = {
        "a": showcase, "b": showcase,
        "bytes": showcase.stat().st_size,
        "expect1": r"Birch\s+Island", "expect2": r"North\s+Pier",
    }
    return created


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


def probe_coexistence(ql_press: Path, notes_dir: Path, sample_md: Path) -> Dict[str, Any]:
    """Check which extension macOS picks when BOTH 0.5.0 and 0.6.0 are enabled."""
    run("pluginkit", "-e", "use", "-i", OLD_ID, check=False, timeout=20)
    run("pluginkit", "-e", "use", "-i", OURS_ID, check=False, timeout=20)
    run("qlmanage", "-r", check=False, timeout=20)
    time.sleep(1.0)
    listing_both = run("pluginkit", "-m", "-v", "-p", "com.apple.quicklook.preview", check=False, timeout=20).stdout
    picked: List[str] = []
    for i in range(1, 4):
        kill_and_wait("BloodPreview")
        kill_and_wait("SimpleMDQLPreview")
        select_in_finder(notes_dir, sample_md)
        run(
            ql_press, "--press", "--variant", "coexist", "--press-num", str(i),
            "--expect1", r"Harbor\s+Beacon", "--expect2", r"stone\s+pier",
            "--capture-ms", "3500", check=False, timeout=60,
        )
        ours_alive = bool(pgrep_exact("BloodPreview"))
        old_alive = bool(pgrep_exact("SimpleMDQLPreview"))
        if ours_alive and not old_alive:
            picked.append("BloodPreview")
        elif old_alive and not ours_alive:
            picked.append("SimpleMDQLPreview")
        elif ours_alive and old_alive:
            picked.append("both")
        else:
            picked.append("neither")

    # Verify explicit switch to BloodPreview works cleanly.
    select_md_provider("ours")
    select_in_finder(notes_dir, sample_md)
    run(
        ql_press, "--press", "--variant", "coexist-ours", "--press-num", "1",
        "--expect1", r"Harbor\s+Beacon", "--expect2", r"stone\s+pier",
        "--capture-ms", "2000", check=False, timeout=60,
    )
    after_switch = "BloodPreview" if pgrep_exact("BloodPreview") else ("SimpleMDQLPreview" if pgrep_exact("SimpleMDQLPreview") else "none")
    return {
        "both_enabled_listing": listing_both,
        "default_picked_3_trials": picked,
        "stable": len(set(picked)) == 1,
        "after_pluginkit_switch_to_ours": after_switch,
    }


def capture_comparison_pictures(
    ql_press: Path, notes_dir: Path, showcase_md: Path, pics_dir: Path
) -> None:
    exe = "/Applications/SimpleMD.app/Contents/MacOS/simplemd-blood"
    for mode, is_dark in (("light", False), ("dark", True)):
        # 1. App Read view via --headless-render
        run(
            exe, "--headless-render", showcase_md, pics_dir / f"read-view-{mode}.png",
            "--width", "720", "--height", "820", "--theme", mode,
            check=False, timeout=30,
        )
        # 2. Finder Quick Look panel in real Light / Dark appearance
        run(
            "osascript", "-e",
            f'tell application "System Events" to tell appearance preferences to set dark mode to {"true" if is_dark else "false"}',
            check=False, timeout=15,
        )
        time.sleep(0.8)
        kill_and_wait("BloodPreview")
        select_in_finder(notes_dir, showcase_md)
        run(
            ql_press, "--press", "--variant", f"showcase-{mode}", "--press-num", "1",
            "--expect1", r"Birch\s+Island", "--expect2", r"North\s+Pier",
            "--capture-ms", "2000",
            "--save-color", pics_dir / f"finder-preview-{mode}.png",
            check=False, timeout=60,
        )
    # Restore Light mode.
    run(
        "osascript", "-e",
        'tell application "System Events" to tell appearance preferences to set dark mode to false',
        check=False, timeout=15,
    )
    time.sleep(0.5)


def benchmark_thumbnails(ql_thumb: Path, notes: Dict[str, Dict[str, Any]], pics_dir: Path) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for kind in ("small", "agents", "big5mb"):
        pa = notes[f"md-{kind}"]["a"]
        pb = notes[f"md-{kind}"]["b"]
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
        out[kind] = {
            "cold_ms": stats_of(cold_vals),
            "warm_ms": stats_of(warm_vals),
        }
    return out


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


def fmt_stat(st: Optional[Dict[str, float]]) -> str:
    if not st:
        return "-"
    return f"{st['median']:.0f} ({st['min']:.0f}-{st['max']:.0f})"


def summarize(presses: List[Dict[str, Any]], keys: List[str]) -> Dict[str, Any]:
    summary: Dict[str, Any] = {}
    for key in keys:
        summary[key] = {}
        for press_num in (1, 2):
            rows = [p for p in presses if p["key"] == key and p["press"] == press_num]
            ok = [p for p in rows if p.get("outcome") == "ok" and isinstance(p.get("word_ms"), (int, float))]
            summary[key][f"p{press_num}"] = {
                "total": len(rows),
                "ok": len(ok),
                "word_ms": stats_of([float(r["word_ms"]) for r in ok]),
                "panel_ms": stats_of([float(r["panel_ms"]) for r in ok if isinstance(r.get("panel_ms"), (int, float))]),
            }
    return summary


def render_markdown(
    mac_id: str,
    with_old: bool,
    env_info: Dict[str, Any],
    sizes: Dict[str, Any],
    coexist: Optional[Dict[str, Any]],
    keys: List[str],
    summary: Dict[str, Any],
    thumbs: Optional[Dict[str, Any]],
    completed_rounds: int,
    total_rounds: int,
) -> str:
    lines = [
        f"# Finished Finder Preview Proof — Mac {mac_id} ({'with 0.5.0 beside it' if with_old else 'clean Mac, Blood only'})",
        "",
        f"Rounds completed: {completed_rounds}/{total_rounds}. "
        f"Display: {env_info.get('screen_width_pt')}x{env_info.get('screen_height_pt')} "
        f"@{env_info.get('scale')}x ({env_info.get('hz')} Hz), macOS {env_info.get('macos_version')}.",
        "",
        "## Preview latency (ms, median and min-max)",
        "",
        "| Case | Press 1 word (ms) | Press 2 word (ms) | P1 ok | P2 ok | P1 panel (ms) | P2 panel (ms) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key in keys:
        s1 = summary[key]["p1"]
        s2 = summary[key]["p2"]
        lines.append(
            f"| `{key}` | {fmt_stat(s1['word_ms'])} | {fmt_stat(s2['word_ms'])} | "
            f"{s1['ok']}/{s1['total']} | {s2['ok']}/{s2['total']} | "
            f"{fmt_stat(s1['panel_ms'])} | {fmt_stat(s2['panel_ms'])} |"
        )

    b, a, d = sizes["before"], sizes["after"], sizes["delta"]
    lines += [
        "",
        "## Bundle & download size",
        "",
        f"- Installed `SimpleMD.app`: {b['installed_bytes']:,} -> {a['installed_bytes']:,} bytes ({d['installed_bytes']:+,} bytes / {d['installed_bytes']/1024:+.1f} KiB)",
        f"- Zip archive: {b['zip_bytes']:,} -> {a['zip_bytes']:,} bytes ({d['zip_bytes']:+,} bytes / {d['zip_bytes']/1024:+.1f} KiB)",
        f"- ULMO `.dmg`: {b['dmg_bytes']:,} -> {a['dmg_bytes']:,} bytes ({d['dmg_bytes']:+,} bytes / {d['dmg_bytes']/1024:+.1f} KiB)",
        f"- `BloodPreview` binary: {a.get('preview_bin_bytes', 0):,} bytes; `BloodThumbnail` binary: {a.get('thumbnail_bin_bytes', 0):,} bytes",
    ]

    if thumbs:
        lines += ["", "## Thumbnails (`BloodThumbnail.appex`, 5 rounds)", ""]
        for k in ("small", "agents", "big5mb"):
            t = thumbs[k]
            lines.append(f"- `{k}`: cold {fmt_stat(t['cold_ms'])} ms, warm {fmt_stat(t['warm_ms'])} ms")

    if coexist:
        lines += [
            "",
            "## Coexistence with SimpleMD 0.5.0",
            "",
            f"- Both enabled, 3 trials picked: `{coexist['default_picked_3_trials']}` (stable={coexist['stable']})",
            f"- After `pluginkit -e use -i {OURS_ID}` + `ignore` 0.5.0: `{coexist['after_pluginkit_switch_to_ours']}`",
        ]

    lines.append("")
    return "\n".join(lines)


def write_checkpoint(
    out_dir: Path,
    mac_id: str,
    with_old: bool,
    env_info: Dict[str, Any],
    sizes: Dict[str, Any],
    coexist: Optional[Dict[str, Any]],
    keys: List[str],
    presses: List[Dict[str, Any]],
    thumbs: Optional[Dict[str, Any]],
    completed_rounds: int,
    total_rounds: int,
) -> None:
    summary = summarize(presses, keys)
    (out_dir / "raw.json").write_text(
        json.dumps({"mac": mac_id, "with_old": with_old, "env": env_info, "sizes": sizes,
                    "coexist": coexist, "thumbs": thumbs, "presses": presses}, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.json").write_text(
        json.dumps({"mac": mac_id, "with_old": with_old, "env": env_info, "sizes": sizes,
                    "coexist": coexist, "thumbs": thumbs, "summary": summary,
                    "completed_rounds": completed_rounds, "total_rounds": total_rounds}, indent=2),
        encoding="utf-8",
    )
    md = render_markdown(mac_id, with_old, env_info, sizes, coexist, keys, summary, thumbs, completed_rounds, total_rounds)
    (out_dir / "summary.md").write_text(md, encoding="utf-8")


def main() -> None:
    require_hosted_mac()
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mac", default="1")
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--with-old", action="store_true")
    args = parser.parse_args()

    out_dir = args.out.resolve()
    pics_dir = out_dir / "pictures"
    out_dir.mkdir(parents=True, exist_ok=True)
    pics_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = Path(os.environ.get("RUNNER_TEMP", "/tmp")).resolve() / "preview-bench"
    temp_dir.mkdir(parents=True, exist_ok=True)
    downloads_dir = Path(os.environ.get("DOWNLOADS", "downloads")).resolve()
    src_dir = Path(__file__).resolve().parent
    blood_dir = src_dir.parents[1]

    ql_press, ql_thumb = compile_helpers(src_dir, temp_dir)
    env_info = json.loads(run(ql_press, "--check", timeout=30).stdout.strip())
    env_info["macos_version"] = run("sw_vers", "-productVersion", timeout=15).stdout.strip()
    print("Environment:", json.dumps(env_info), flush=True)

    sizes = build_and_measure_app(blood_dir, temp_dir)
    if args.with_old:
        print("Installing SimpleMD 0.5.0 beside SimpleMD Blood...", flush=True)
        install_old_app(downloads_dir, temp_dir)

    run("qlmanage", "-r", check=False, timeout=30)
    run("qlmanage", "-r", "cache", check=False, timeout=30)
    time.sleep(2.0)

    notes_dir = Path.home() / "PreviewBenchNotes"
    notes = create_notes(notes_dir, blood_dir)
    prepare_finder(notes_dir)

    # One uncounted warmup press on .txt.
    select_in_finder(notes_dir, notes["txt-small"]["a"])
    warm = run(ql_press, "--press", "--variant", "warmup-txt", "--press-num", "0",
               "--capture-ms", "2000", check=False, timeout=60)
    print("Warmup:", warm.stdout.strip(), flush=True)

    coexist = None
    if args.with_old:
        print("Probing 0.5.0 + BloodPreview coexistence...", flush=True)
        coexist = probe_coexistence(ql_press, notes_dir, notes["md-small"]["a"])
        print("Coexistence:", json.dumps({k: v for k, v in coexist.items() if k != "both_enabled_listing"}), flush=True)
        select_md_provider("ours")

    plugins_txt = run("pluginkit", "-m", "-v", "-p", "com.apple.quicklook.preview", check=False, timeout=20).stdout
    (out_dir / "pluginkit.txt").write_text(plugins_txt, encoding="utf-8")

    # Capture Light & Dark Finder preview pictures next to app Read view.
    print("Capturing Light & Dark comparison screenshots...", flush=True)
    capture_comparison_pictures(ql_press, notes_dir, notes["showcase"]["a"], pics_dir)

    # Time BloodThumbnail.appex.
    print("Timing BloodThumbnail.appex...", flush=True)
    thumbs = benchmark_thumbnails(ql_thumb, notes, pics_dir)
    print("Thumbnails:", json.dumps(thumbs), flush=True)

    # Define timed cases.
    ours_and_txt = [
        ("txt-small", "txt-small", None, 1800),
        ("ours-small", "md-small", "BloodPreview", 1800),
        ("ours-agents", "md-agents", "BloodPreview", 1800),
        ("ours-big5mb", "md-big5mb", "BloodPreview", 1800),
    ]
    if not args.with_old:
        ours_and_txt += [
            ("txt-agents", "txt-agents", None, 1800),
            ("txt-big5mb", "txt-big5mb", None, 1800),
        ]
    old_cases = [
        ("old-0.5.0-small", "md-small", "SimpleMDQLPreview", 4200),
        ("old-0.5.0-agents", "md-agents", "SimpleMDQLPreview", 4500),
        ("old-0.5.0-big5mb", "md-big5mb", "SimpleMDQLPreview", 6000),
    ] if args.with_old else []

    all_keys = [c[0] for c in ours_and_txt] + [c[0] for c in old_cases]
    presses: List[Dict[str, Any]] = []
    rng = random.Random(int(args.mac) * 100 + 7 if args.mac.isdigit() else 107)
    fail_pics: Dict[str, int] = {}

    write_checkpoint(out_dir, args.mac, args.with_old, env_info, sizes, coexist, all_keys, presses, thumbs, 0, args.rounds)

    def run_case(key: str, note_id: str, exec_name: Optional[str], cap_ms: int, r: int) -> None:
        info = notes[note_id]
        for press_num, target in ((1, info["a"]), (2, info["b"])):
            select_in_finder(notes_dir, target)
            if exec_name and press_num == 1:
                kill_and_wait(exec_name)
                time.sleep(0.08)
            cmd = [
                ql_press, "--press",
                "--variant", key,
                "--press-num", str(press_num),
                "--expect1", info["expect1"],
                "--expect2", info["expect2"],
                "--capture-ms", str(cap_ms),
            ]
            save_last = None
            if r == 1:
                save_last = pics_dir / f"{key}-p{press_num}.png"
            elif fail_pics.get(key, 0) < 2:
                save_last = pics_dir / f"fail-{key}-r{r}-p{press_num}.png"
            if save_last:
                cmd += ["--save-last", str(save_last)]

            proc = run(*cmd, check=False, timeout=90)
            line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "{}"
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                row = {"outcome": "bad_json", "raw": line[:200]}
            if save_last and r > 1:
                if row.get("outcome") == "ok":
                    save_last.unlink(missing_ok=True)
                else:
                    fail_pics[key] = fail_pics.get(key, 0) + 1
            row.update(round=r, key=key, press=press_num, file=target.name, bytes=info["bytes"],
                       load_avg=round(os.getloadavg()[0], 2))
            presses.append(row)
            w = row.get("word_ms")
            p = row.get("panel_ms")
            print(
                f"  {key:18s} r{r:02d} p{press_num}: {row.get('outcome'):8s} "
                f"word={f'{w:.1f}ms' if isinstance(w, (int, float)) else '-':>9s} "
                f"panel={f'{p:.1f}ms' if isinstance(p, (int, float)) else '-':>8s}",
                flush=True,
            )
            time.sleep(0.18 if press_num == 1 else 0.25)
        if exec_name:
            kill_and_wait(exec_name)

    for r in range(1, args.rounds + 1):
        print(f"[round {r}/{args.rounds}]", flush=True)
        g_ours = list(ours_and_txt)
        rng.shuffle(g_ours)
        if not args.with_old:
            for c in g_ours:
                run_case(*c, r)
        else:
            g_old = list(old_cases)
            rng.shuffle(g_old)
            groups = [("ours", g_ours), ("old", g_old)] if (r % 2 == 1) else [("old", g_old), ("ours", g_ours)]
            for provider, cases in groups:
                select_md_provider(provider)
                for c in cases:
                    run_case(*c, r)
        # Flush full results after every round so a cut-off job loses nothing.
        write_checkpoint(out_dir, args.mac, args.with_old, env_info, sizes, coexist, all_keys, presses, thumbs, r, args.rounds)

    print("\n" + (out_dir / "summary.md").read_text(encoding="utf-8"), flush=True)


if __name__ == "__main__":
    main()
