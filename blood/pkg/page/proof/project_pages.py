"""Compare pinned source with exports in shallow project checkouts. No project commands."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from lxml import html
from static import inspect


def rows(new, another=False):
    if not new and not another:
        for i, line in enumerate(Path("pkg/page/mdx-static.tsv").read_text().splitlines()):
            split, repo, rev, path = line.split("\t")
            if split == "dev":
                yield "d" + str(i), repo, rev, path, None
    name = "mdx-next" if another else "mdx-projects" if new else "mdx-pages"
    for i, line in enumerate(Path(f"pkg/page/{name}.tsv").read_text().splitlines()):
        repo, rev, path, blob = line.split("\t")
        yield ("h" if another else "n" if new else "p") + str(i), repo, rev, path, blob


def git(folder, *args):
    return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", "-c", "submodule.recurse=false",
                                    "-c", "protocol.file.allow=never", *args], cwd=folder,
                                   env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
                                        "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"}, timeout=420).decode().strip()


def fetch(item):
    repo, rev = item
    dest = projects / repo
    dest.mkdir(parents=True)
    git(dest, "init", "-q")
    git(dest, "remote", "add", "origin", f"https://github.com/{repo}.git")
    git(dest, "fetch", "--no-tags", "--depth=1", "-q", "origin", rev)
    git(dest, "checkout", "-q", "--detach", rev)


def render(row):
    key, repo, rev, path, expected = row
    folder = projects / repo
    file = folder / path
    assert file.resolve() == file and file.is_relative_to(folder) and ".." not in file.parts
    raw = file.read_bytes()
    blob = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    assert blob == git(folder, "rev-parse", f"HEAD:{path}") and (not expected or expected == blob)
    if args.isolated:
        with TemporaryDirectory() as tmp:
            copy = Path(tmp) / file.name
            copy.write_bytes(raw)
            return rendered(key, copy, raw)
    return rendered(key, file, raw)


def rendered(key, file, raw):
    article = target / (key + ".html")
    with (target / (key + ".log")).open("x") as log:
        for out, flags in [(article, ["--html"])] + [
                (target / f"{key}-{theme}.png", ["--width", "760", "--height", "1120", "--theme", theme])
                for theme in ("light", "dark")]:
            subprocess.run([binary, "--headless-render", file, out, *flags], timeout=30,
                           check=True, stdout=log, stderr=log)
            if out.suffix == ".png":
                assert out.read_bytes()[16:24] == bytes.fromhex("000005f0000008c0")
    assert file.read_bytes() == raw
    result = inspect(raw.decode(), article)
    a = html.parse(str(article)).xpath("//article")[0]
    for disclosure in a.xpath(".//details[not(@open)]"):
        disclosure.drop_tree()
    names = [el.text_content() for el in a.xpath(".//pre/preceding-sibling::*[1][self::p]/code")]
    captions = [next(filter(None, m)) for m in re.findall(
        r'''^ *```[^\n]*?\s(?:\[([^\]\n]+)\]|(?:title|filename|file)=(?:"([^"]+)"|'([^']+)'|(\S+)))''',
        raw.decode(), re.M)]
    missing = list((Counter(captions) - Counter(names)).elements())
    return "\t".join([key, sha256(raw).hexdigest(), str(len(a.xpath(".//img"))), str(missing), result])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("projects", type=Path)
    ap.add_argument("binary", type=Path)
    ap.add_argument("target", type=Path)
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--new", action="store_true")
    ap.add_argument("--next", action="store_true")
    ap.add_argument("--isolated", action="store_true")
    args = ap.parse_args()
    binary = args.binary.resolve(strict=True)
    target = args.target.resolve()
    projects = args.projects.resolve()
    files = list(rows(args.new, args.next))
    repos = {r: c for _, r, c, _, _ in files}
    assert len(files) == (50 if args.new or args.next else 80)
    if args.fetch:
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(fetch, repos.items()))
    for repo, rev in repos.items():
        assert git(projects / repo, "rev-parse", "HEAD") == rev
        assert git(projects / repo, "rev-parse", "--is-shallow-repository") == "true"
    target.mkdir(parents=True)
    print("load", os.getloadavg(), flush=True)
    with ThreadPoolExecutor(2) as pool, (target / "review.tsv").open("x") as log:
        for line in pool.map(render, files):
            print(line, file=log, flush=True)
    print(len(files), "files", len(repos), "projects")
