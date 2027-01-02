#!/usr/bin/env python3
"""Count SimpleMD's own app source by language, in bytes and lines.

Excludes tests, proofs, benchmarks, packaging, tooling, spikes, unshipped
extensions, generated files, third-party code, and non-source files.
Run from the repository root or from blood/:
    python3 blood/packaging/language_share.py
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]  # blood/

OWN_BLOOD_PKGS = {
    "code",
    "diagram",
    "mactext",
    "markdown",
    "page",
    "paint",
    "session",
    "store",
    "text",
}

GENERATED_FILES = {
    "pkg/page/palettes.blood": "generated (by app/proof/themes.py)",
    "pkg/markdown/unicode_tables.blood": "generated (Unicode punctuation table)",
    "pkg/markdown/word_table.blood": "generated (Unicode heading-word table)",
    "pkg/ui/ui_host_abi_gen.h": "generated (from pkg/ui Blood ABI)",
    "pkg/ui/mac/shaders_metallib.inc": "generated (Metal shader library)",
    "pkg/ui/mac/shaders.metallib": "generated (compiled Metal shader library)",
}

THIRD_PARTY_FILES = {
    "pkg/markdown/emoji_table.blood": "third-party data (gemoji 8.1.0)",
    "pkg/markdown/fold_table.blood": "third-party data (Blood md package)",
    "pkg/page/formula_symbols.blood": "third-party data (KaTeX 0.19.0)",
    "pkg/ui/linux/wayland_stubs.c": "third-party (upstream Blood ui stub)",
}

TEST_AND_PROOF_FILES = {
    "app/drive.blood": "proof/test harness (--headless-drive)",
    "app/journal_probe.blood": "test probe (saving journal)",
    "app/native/test_tabs.inc": "test helper (synthetic tab events)",
    "app/native/resources.inc": "test helper (instrumented reader metrics)",
    "app/shared/search_tests.c": "test",
    "app/shared/settings_tests.h": "test helper",
    "app/shared/versions_tests.h": "test helper",
    "pkg/markdown/check.blood": "test/fuzzer tree checker",
    "pkg/markdown/proof.blood": "benchmark/proof harness",
    "pkg/page/even.blood": "test shaper",
    "pkg/paint/scroll.c": "test (standalone C damage test)",
}

# Which systems compile each shared C file under app/shared/, pkg/mactext/, pkg/store/native/
SHARED_C_SYSTEMS = {
    "app/shared/controls.h": ("linux", "windows"),
    "app/shared/default.inc": ("windows",),
    "app/shared/feed.h": ("macos", "linux", "windows"),
    "app/shared/find_bar.h": ("linux", "windows"),
    "app/shared/find_input.h": ("linux", "windows"),
    "app/shared/images.h": ("linux", "windows"),
    "app/shared/original.h": ("macos", "linux", "windows"),
    "app/shared/paper.h": ("linux", "windows"),
    "app/shared/photos.inc": ("linux", "windows"),
    "app/shared/progress.inc": ("linux", "windows"),
    "app/shared/search.h": ("linux", "windows"),
    "app/shared/settings.inc": ("linux", "windows"),
    "app/shared/speech.h": ("linux", "windows"),
    "app/shared/update.h": ("macos", "linux", "windows"),
    "app/shared/update_config.h": ("macos", "linux", "windows"),
    "app/shared/versions.h": ("macos", "linux", "windows"),
    "pkg/mactext/edges.h": ("linux", "windows"),
    "pkg/store/native/answers.h": ("macos", "linux"),
    "pkg/store/native/leftovers.h": ("macos", "linux"),
    "pkg/store/native/looks.h": ("macos", "linux", "windows"),
    "pkg/store/native/git.c": ("macos", "linux"),
}

CODE_EXTS = {".blood", ".c", ".cpp", ".h", ".m", ".mm", ".inc", ".swift"}
SYSTEMS = ("macos", "windows", "linux")
SYSTEM_LABELS = {"macos": "macOS", "windows": "Windows", "linux": "Linux"}
LANG_ORDER = ("Blood", "C", "Objective-C", "C++")


def classify(rel: Path) -> tuple[str, tuple[str, ...] | str]:
    """Return ('count', (lang, systems_tuple)) or ('skip', reason)."""
    s = rel.as_posix()
    parts = rel.parts
    top = parts[0]
    ext = rel.suffix.lower()

    if top in ("build", ".git"):
        return ("skip", "build output")
    if top == "bench":
        return ("skip", "benchmarks")
    if top == "packaging":
        return ("skip", "packaging")
    if top in ("tools", "spikes"):
        return ("skip", "tooling" if top == "tools" else "spikes")
    if top in ("docs", "pictures") or len(parts) == 1:
        return ("skip", "docs/assets/workspace metadata")
    if top in ("linux", "windows"):
        return ("skip", "packaging/platform test harness")

    if s in GENERATED_FILES:
        return ("skip", GENERATED_FILES[s])
    if s in THIRD_PARTY_FILES:
        return ("skip", THIRD_PARTY_FILES[s])
    if s in TEST_AND_PROOF_FILES:
        return ("skip", TEST_AND_PROOF_FILES[s])

    # Third-party Blood UI toolkit, except SimpleMD's own GTK host in pkg/ui/linux/
    if top == "pkg" and len(parts) > 1 and parts[1] == "ui":
        if len(parts) > 2 and parts[2] == "linux":
            if ext in (".c", ".h", ".inc"):
                return ("count", ("C", ("linux",)))
            return ("skip", "non-source")
        return ("skip", "third-party (patched Blood v0.0.30 pkg/ui)")

    if top == "pkg" and (len(parts) < 2 or parts[1] not in OWN_BLOOD_PKGS):
        return ("skip", "other package")

    # Exclude nested tests, proofs, benchmarks, fixtures, integrations, unshipped previews
    if "proof" in parts:
        return ("skip", "proofs")
    if "bench" in parts or "judge" in parts or "probe" in parts:
        return ("skip", "benchmarks")
    if "integrations" in parts:
        return ("skip", "packaging/integrations")
    if "examples" in parts or "samples" in parts:
        return ("skip", "test/benchmark fixtures")
    if top == "app" and len(parts) >= 3 and parts[1] == "native" and parts[2] == "preview":
        return ("skip", "unshipped (Finder preview extensions omitted from 0.6.0)")

    if rel.name in ("package.blood", "workspace.blood"):
        return ("skip", "package manifest")
    if rel.name.endswith("_tests.blood") or "_test." in rel.name or "_tests." in rel.name:
        return ("skip", "tests")
    if ext not in CODE_EXTS:
        return ("skip", "non-source")

    # Shared Blood code
    if ext == ".blood":
        return ("count", ("Blood", SYSTEMS))

    # Shared C helpers
    if s in SHARED_C_SYSTEMS:
        return ("count", ("C", SHARED_C_SYSTEMS[s]))

    # macOS native code (Objective-C & C)
    if s.startswith("app/native/"):
        return ("count", ("Objective-C", ("macos",)))
    if s.startswith("pkg/mactext/native/"):
        return ("count", ("Objective-C", ("macos",)))
    if s == "pkg/store/native/files.c":
        return ("count", ("C", ("macos",)))

    # Windows native code (C++ & C)
    if s.startswith("app/windows/"):
        lang = "C" if ext == ".c" else "C++"
        return ("count", (lang, ("windows",)))
    if s in ("pkg/store/native/windows.c", "pkg/store/native/git_windows.c"):
        return ("count", ("C", ("windows",)))

    # Linux native code (C)
    if s.startswith("app/linux/") or s.startswith("pkg/mactext/linux/") or s == "pkg/store/native/linux.c":
        return ("count", ("C", ("linux",)))

    return ("skip", f"unclassified ({ext})")


def count_file(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    lines = data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
    return len(data), lines


def print_table(title: str, rows: dict[str, list[int]]) -> None:
    tot_f = sum(v[0] for v in rows.values())
    tot_b = sum(v[1] for v in rows.values())
    tot_l = sum(v[2] for v in rows.values())
    print(f"\n=== {title} ===")
    print(f"{'Language':14s} {'Files':>6s} {'Bytes':>11s} {'% Bytes':>8s} {'Lines':>9s} {'% Lines':>8s}")
    for lang in LANG_ORDER:
        f, b, l = rows.get(lang, [0, 0, 0])
        if f == 0:
            continue
        pb = 100.0 * b / tot_b if tot_b else 0.0
        pl = 100.0 * l / tot_l if tot_l else 0.0
        print(f"{lang:14s} {f:6d} {b:11,d} {pb:7.1f}% {l:9,d} {pl:7.1f}%")
    native_b = tot_b - rows.get("Blood", [0, 0, 0])[1]
    native_l = tot_l - rows.get("Blood", [0, 0, 0])[2]
    native_f = tot_f - rows.get("Blood", [0, 0, 0])[0]
    pnb = 100.0 * native_b / tot_b if tot_b else 0.0
    pnl = 100.0 * native_l / tot_l if tot_l else 0.0
    print("-" * 62)
    print(f"{'Native total':14s} {native_f:6d} {native_b:11,d} {pnb:7.1f}% {native_l:9,d} {pnl:7.1f}%")
    print(f"{'All source':14s} {tot_f:6d} {tot_b:11,d} {'100.0%':>8s} {tot_l:9,d} {'100.0%':>8s}")


def main() -> int:
    summary_only = "--summary" in sys.argv[1:]
    counted: list[tuple[str, str, tuple[str, ...], int, int]] = []
    skipped_by_reason: dict[str, list[tuple[str, int]]] = defaultdict(list)

    per_sys: dict[str, dict[str, list[int]]] = {
        s: defaultdict(lambda: [0, 0, 0]) for s in SYSTEMS
    }
    total: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        kind, info = classify(rel)
        if kind == "skip":
            assert isinstance(info, str)
            skipped_by_reason[info].append((f"blood/{rel.as_posix()}", path.stat().st_size))
            continue
        lang, systems = info  # type: ignore[misc]
        b, l = count_file(path)
        counted.append((f"blood/{rel.as_posix()}", lang, systems, b, l))
        total[lang][0] += 1
        total[lang][1] += b
        total[lang][2] += l
        for sys_name in systems:
            per_sys[sys_name][lang][0] += 1
            per_sys[sys_name][lang][1] += b
            per_sys[sys_name][lang][2] += l

    print("SimpleMD own app source by language (excluding tests, proofs, benchmarks,")
    print("packaging, tooling, spikes, unshipped previews, generated & third-party files)")
    print_table("Total (all systems, deduplicated)", total)
    for s in SYSTEMS:
        print_table(f"{SYSTEM_LABELS[s]} build", per_sys[s])

    if summary_only:
        return 0

    print(f"\n=== Counted files ({len(counted)}) ===")
    for path_s, lang, systems, b, l in counted:
        scope = "all" if len(systems) == 3 else ",".join(systems)
        print(f"  {lang:12s} [{scope:13s}] {b:8,d} B {l:5,d} L  {path_s}")

    total_skipped = sum(len(v) for v in skipped_by_reason.values())
    print(f"\n=== Left out ({total_skipped} files) ===")
    for reason in sorted(skipped_by_reason):
        items = skipped_by_reason[reason]
        bytes_sum = sum(b for _, b in items)
        print(f"\n  -- {reason}: {len(items)} files ({bytes_sum:,d} B) --")
        for path_s, b in items:
            print(f"     {b:9,d} B  {path_s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
