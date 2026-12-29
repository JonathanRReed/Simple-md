"""Shallow documentation checkouts. Run from blood on a disposable Linux host."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import os
import re
import subprocess

# Only these subdirectories qualify as documentation in a general repository.
DOCS = set("doc docs documentation content pages website websites site learn guides guide wiki manual versioned_docs".split())
SKIP = set("node_modules vendor examples fixtures __fixtures__ tests test __tests__ e2e dist build .github .git".split())
TEXT = {".mdx", ".md", ".json", ".astro", ".ts", ".tsx", ".jsx", ".js", ".mjs"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".avif"}
ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
           GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")


def git(folder, *args, data=None):
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=/dev/null", "-c", "submodule.recurse=false",
         "-c", "protocol.file.allow=never", *args], cwd=folder, env=ENV,
        input=data, stderr=subprocess.PIPE, timeout=180)


def documents(folder, repo, rev):
    """Use Git tree metadata only. Do not check out links or submodules."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or ".." in repo:
        raise ValueError("invalid project")
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / ".git").exists():
        git(folder, "init", "-q")
        git(folder, "remote", "add", "origin", f"https://github.com/{repo}.git")
    if not (folder / ".git/shallow").exists():
        git(folder, "fetch", "--no-tags", "--depth=1", "--filter=blob:none", "-q", "origin", rev)
    head = git(folder, "rev-parse", "FETCH_HEAD" if rev == "HEAD" else rev + "^{commit}").decode().strip()
    assert rev in ("HEAD", head)
    assert git(folder, "rev-parse", "--is-shallow-repository").strip() == b"true"
    docs_site = repo.lower().split("/")[1] in {"docs", "documentation"} or repo.lower().endswith("-docs")
    entries = {}
    for entry in git(folder, "ls-tree", "-rz", head).split(b"\0"):
        if not entry.startswith(b"100"):
            continue
        desc, path = entry.decode(errors="replace").split("\t", 1)
        parts = set(path.lower().split("/")[:-1])
        if parts & SKIP or not (parts & DOCS or (docs_site and parts)):
            continue
        if any(c in path for c in "\n\r\t\\\ufffd") or path.endswith(" "):
            continue
        if Path(path).suffix.lower() in TEXT | IMAGES:
            entries[path] = desc.split()[2]
    return head, entries


def pages(entries):
    return sorted((p for p in entries if p.endswith(".mdx")),
                  key=lambda p: sha256(p.encode()).digest())


def discover(repo):
    try:
        head, files = documents(root / repo, repo, "HEAD")
        count = len({files[p] for p in pages(files)})
        if count >= 12:
            return repo, head, count
    except (subprocess.SubprocessError, OSError):
        pass


def checkout(row):
    split, repo, rev, _ = row
    folder = root / repo
    _, files = documents(folder, repo, rev)

    def sparse(paths):
        # Literal anchored paths, including dynamic route names in brackets.
        patterns = "".join("/" + re.sub(r"([*?\[\]])", r"\\\1", p) + "\n" for p in sorted(paths))
        git(folder, "sparse-checkout", "set", "--no-cone", "--stdin", data=patterns.encode())

    paths = {p for p in files if Path(p).suffix.lower() in TEXT}
    sparse(paths)
    git(folder, "checkout", "-q", "--detach", rev)
    selected, seen, images = [], set(), set()
    for path in pages(files):
        if files[path] in seen:
            continue
        page = folder / path
        assert page.resolve() == page and page.is_file()
        if not 450 <= page.stat().st_size <= 16000:
            continue
        raw = page.read_bytes()
        try:
            source = raw.decode()
        except UnicodeDecodeError:
            continue
        images.update(re.findall(r"""[^\s/()'"<>]+\.(?:png|jpe?g|webp|svg|gif|avif)\b""", source, re.I))
        seen.add(files[path])
        selected.append((split, repo, rev, path, files[path]))
        if len(selected) == 96:
            break
    if images:
        sparse(paths | {p for p in files if Path(p).name in images})
    return selected


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("pins", type=Path)
    ap.add_argument("--discover", type=Path, help="ordered candidate project names")
    args = ap.parse_args()
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        if args.discover:
            candidates = dict.fromkeys(args.discover.read_text().split())
            by_head = {}
            for item in pool.map(discover, candidates):
                if item:
                    by_head.setdefault(item[1], item)
            eligible = sorted(by_head.values(), key=lambda r: (-r[2], r[0]))
            with args.pins.open("x") as f:
                for i, (repo, rev, count) in enumerate(eligible[:len(eligible)//2*2]):
                    print(("open", "held")[i % 2], repo, rev, count, sep="\t", file=f)
            print(len(eligible)//2, "projects per half")
        else:
            rows = [s.split("\t") for s in args.pins.read_text().splitlines()]
            with (root / "pages.tsv").open("x") as f:
                seen = set()
                for group in pool.map(checkout, rows):
                    for line in group:
                        if line[-1] in seen:
                            continue
                        seen.add(line[-1])
                        print(*line, sep="\t", file=f)
