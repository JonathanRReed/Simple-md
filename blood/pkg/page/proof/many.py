"""Export a frozen half once. Keep per-page evidence only on the open half."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from content import inspect


def check(row):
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
            run = subprocess.run([binary, "--headless-render", page, out, "--html"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=5, env=env)
            elapsed = monotonic() - start
            if run.returncode:
                misses = {"crash" if run.returncode < 0 else "error": run.returncode}
            else:
                try:
                    misses = inspect(raw.decode(), out.read_bytes(), page, project)
                except Exception as e:
                    misses = {"checker": type(e).__name__}
                if run.stderr:
                    misses["diagnostic"] = "stderr"
        except subprocess.TimeoutExpired:
            elapsed = monotonic() - start
            misses = {"timeout": 5}
        if elapsed > 1:
            misses["slow"] = round(elapsed, 4)
        if page.read_bytes() != raw:
            raise RuntimeError("source changed")
        return {"repo": repo, "file": name, "blob": blob, "ms": round(elapsed * 1000, 2), "misses": misses}


def summarize(results):
    flags, first = Counter(), Counter()
    for r in results:
        flags.update(r["misses"].keys())
        first[next(iter(r["misses"]), "clear")] += 1
    return dict(pages=len(results), projects=len({r["repo"] for r in results}), first=first,
                flags=flags, max_ms=max(r["ms"] for r in results))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("split", choices=["open", "held"])
    ap.add_argument("binary", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    root, binary = args.root.resolve(), args.binary.resolve(strict=True)
    manifest = root / "pages.tsv"
    rows = [s.split("\t") for s in manifest.read_text().splitlines() if s.startswith(args.split + "\t")]
    assert len(rows) == len({r[-1] for r in rows})
    args.output.mkdir(parents=True)
    print("load", os.getloadavg(), flush=True)
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(check, rows))
    if args.split == "open":
        with (args.output / "results.jsonl").open("x") as f:
            for result in results:
                print(json.dumps(result, ensure_ascii=False), file=f)
    totals = summarize(results)
    totals.update(manifest=sha256(manifest.read_bytes()).hexdigest(), binary=sha256(binary.read_bytes()).hexdigest())
    receipt = json.dumps(totals, indent=2)
    (args.output / "totals.json").write_text(receipt + "\n")
    print(receipt)
