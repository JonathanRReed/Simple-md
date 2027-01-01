"""Score one export per page with both frozen content.py and repaired content2.py.

For the held half (or --totals-only), print and store totals only: no page names, no causes.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

import content
import content2


STRIP_IMAGE_DATA = re.compile(rb"(data:image/[a-zA-Z0-9.+-]+;base64,)[A-Za-z0-9+/=]+")


def score_one(row, root, binary, articles_dir=None):
    _, repo, rev, name, blob = row
    project = root / repo
    page = project / name
    assert page.resolve() == page and page.is_relative_to(project)
    raw = page.read_bytes()
    assert sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == blob
    with TemporaryDirectory() as d:
        out = Path(d) / "article.html"
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=d, SIMPLEMD_BLOOD_EDIT_ONLY=str(project))
        start = monotonic()
        try:
            run = subprocess.run(
                [binary, "--headless-render", page, out, "--html"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=5,
                env=env,
            )
            elapsed = monotonic() - start
            if run.returncode:
                code_err = {"crash" if run.returncode < 0 else "error": run.returncode}
                old_misses = dict(code_err)
                new_missing = dict(code_err)
                new_wrong = {}
            else:
                data = out.read_bytes()
                source = raw.decode()
                try:
                    old_misses = content.inspect(source, data, page, project)
                except Exception as e:
                    old_misses = {"checker": type(e).__name__}
                try:
                    res2 = content2.check(source, data, page, project)
                    new_missing = res2["missing"]
                    new_wrong = res2["wrong"]
                except Exception as e:
                    new_missing = {"checker": type(e).__name__}
                    new_wrong = {}
                if run.stderr:
                    old_misses["diagnostic"] = "stderr"
                    new_wrong.setdefault("diagnostic", "stderr")
                if articles_dir is not None and (old_misses or new_missing or new_wrong):
                    (articles_dir / blob).write_bytes(STRIP_IMAGE_DATA.sub(rb"\1", data))
        except subprocess.TimeoutExpired:
            elapsed = monotonic() - start
            old_misses = {"timeout": 5}
            new_missing = {"timeout": 5}
            new_wrong = {}
        if elapsed > 1:
            slow = round(elapsed, 4)
            old_misses["slow"] = slow
            new_missing["slow"] = slow
        if page.read_bytes() != raw:
            raise RuntimeError("source changed")
        return {
            "repo": repo,
            "file": name,
            "blob": blob,
            "ms": round(elapsed * 1000, 2),
            "old_misses": old_misses,
            "new_missing": new_missing,
            "new_wrong": new_wrong,
        }


def summarize(results):
    old_flags, old_first = Counter(), Counter()
    new_missing_flags, new_wrong_flags = Counter(), Counter()
    changes = Counter()
    new_clear = 0
    new_shown_wrongly = 0
    new_missing_only = 0
    for r in results:
        om = r["old_misses"]
        nm = r["new_missing"]
        nw = r["new_wrong"]
        old_flags.update(om.keys())
        old_first[next(iter(om), "clear")] += 1
        new_missing_flags.update(nm.keys())
        new_wrong_flags.update(nw.keys())
        old_ok = not om
        new_ok = not nm and not nw
        if new_ok:
            new_clear += 1
        elif nw:
            new_shown_wrongly += 1
        else:
            new_missing_only += 1
        if old_ok and new_ok:
            changes["both_clear"] += 1
        elif not old_ok and not new_ok:
            changes["both_incomplete"] += 1
        elif not old_ok and new_ok:
            changes["old_fail_new_clear"] += 1
        else:
            changes["old_clear_new_fail"] += 1
        if old_ok and nw:
            changes["old_clear_new_wrong"] += 1
    return {
        "pages": len(results),
        "projects": len({r["repo"] for r in results}),
        "max_ms": max((r["ms"] for r in results), default=0),
        "old": {
            "clear": old_first["clear"],
            "incomplete": len(results) - old_first["clear"],
            "first": dict(old_first),
            "flags": dict(old_flags),
        },
        "new": {
            "clear": new_clear,
            "incomplete": len(results) - new_clear,
            "missing_only": new_missing_only,
            "shown_wrongly": new_shown_wrongly,
            "missing_flags": dict(new_missing_flags),
            "wrong_flags": dict(new_wrong_flags),
        },
        "changes": dict(changes),
    }


def run_split(root, split, binary, output, totals_only=False, articles=False, workers=3):
    if split == "held":
        if articles:
            raise ValueError("held projects produce totals only")
        totals_only = True
    root = root.resolve()
    binary = binary.resolve(strict=True)
    manifest = root / "pages.tsv"
    rows = [s.split("\t") for s in manifest.read_text().splitlines() if s.startswith(split + "\t")]
    assert len(rows) == len({r[-1] for r in rows})
    output.mkdir(parents=True)
    articles_dir = output if (articles and not totals_only) else None
    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(lambda r: score_one(r, root, binary, articles_dir), rows))
    if not totals_only:
        with (output / "results.jsonl").open("x") as f:
            for result in results:
                print(json.dumps(result, ensure_ascii=False), file=f)
    totals = summarize(results)
    totals.update(
        split=split,
        manifest=sha256(manifest.read_bytes()).hexdigest(),
        binary=sha256(binary.read_bytes()).hexdigest(),
        content_sha256=sha256(Path(content.__file__).read_bytes()).hexdigest(),
        content2_sha256=sha256(Path(content2.__file__).read_bytes()).hexdigest(),
    )
    receipt = json.dumps(totals, indent=2)
    (output / "totals.json").write_text(receipt + "\n")
    return totals, receipt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("split", choices=["open", "held"])
    ap.add_argument("binary", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--totals-only", action="store_true", help="store and print totals only (always on for held)")
    ap.add_argument("--articles", action="store_true", help="save stripped HTML articles for open pages with flags")
    args = ap.parse_args()
    if args.split == "held" and args.articles:
        ap.error("held projects produce totals only")
    print("load", os.getloadavg(), flush=True)
    _, receipt = run_split(args.root, args.split, args.binary, args.output, args.totals_only, args.articles)
    print(receipt)
