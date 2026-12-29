"""Classify flags alongside the frozen content check. Never log individual held results."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha1, sha256
from pathlib import Path
import json
import os
import re
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import unquote

from lxml import html
from content import PROP, balanced, inspect, read_source, words
from many import summarize
from many_projects import git

# Local source and a literal property are evidence of recoverable content,
# not a claim that a working control can be reconstructed without the site.
LIVE = set("""InteractiveExample ComponentPreview ExampleTabs Demo LivePreview Playground
Stackblitz CodeSandbox SandpackEmbed ThreadingSimulation Play Video video YouTube YouTubeGrid
MuxVideo iframe Gated SnackInline RulePlaygroundLink Interactive VideoAside""".split())
GENERATED = set("""ParametersTable Typedoc APIDocs ComponentCardList
Screenshot FlavorSwitcher DocsCategory BlogAuthors OverviewPage ShowcaseSites Generated
ThemeGrid Installation PropertiesTable""".split())
ICON = set("Icon BiInfoCircle".split())
IMG = {"img", "Image", "ThemedImage", "Frame"}
IMPORT = re.compile(r"""^import\s+([\w$]+)\s+from\s+['"]([^'"]+)""", re.M)
FENCES = re.compile(r"(?ms)^\s*(`{3,}|~{3,})[^\n]*\n.*?^\s*\1\s*$|\{/\*.*?\*/\}|<!--.*?-->")
MARKDOWN_IMAGE = re.compile(r"""!\[([^\]\n]*)\]\(<?([^\s)>]+)""")
EVIDENCE = ("local", "omitted", "runtime", "remote", "unknown")


@lru_cache(maxsize=4)
def tree(root):
    # Names only. Do not fetch a blob outside the sparse documentation checkout.
    return {s.split(b"\t", 1)[1].decode(errors="replace")
            for s in git(root, "ls-tree", "-rz", "HEAD").split(b"\0") if s.startswith(b"100")}


def location(root, page, target):
    if not target or len(target) > 1024:
        return "unknown"
    if target.startswith(("http:", "https:", "//", "data:")):
        return "remote"
    target = unquote(target.removeprefix("!!raw-loader!").partition("?")[0].partition("#")[0])
    if not target or "\x00" in target or "\\" in target:
        return "unknown"
    relative = page.relative_to(root)
    candidates = [relative.parent / target]
    if target.startswith(("/", "@site/", "@/", "~/", "@components/")):
        name = target.removeprefix("@site/").removeprefix("@/").removeprefix("~/").replace("@components/", "src/components/").lstrip("/")
        candidates = [folder / prefix / name for folder in relative.parents
                      for prefix in ("", "public", "static", "content", "src")]
    elif not target.startswith("."):
        candidates.extend(Path(p) / target for p in ("", "includes", "docs/includes", "docs/_snippets",
                                                     "_snippets", "website/content/partials", "docs/content/partials"))
    paths = []
    for path in candidates:
        key = os.path.normpath(path)
        if key.startswith(("/", "../")):
            continue
        paths.append(key)
        if not path.suffix:
            paths.extend(key + ext for ext in (".mdx", ".tsx", ".jsx", ".astro"))
    present = [p for p in paths if p in tree(root)]
    if any((root / p).is_file() for p in present):
        return "local"
    return "omitted" if present else "unknown"


def references(source):
    """Index literal tags and picture references without evaluating expressions."""
    targets = dict(IMPORT.findall(source))
    for group, path in re.findall(r"""^import\s*\{([^}]+)\}\s*from\s*['"]([^'"]+)""", source, re.M):
        for binding in group.split(","):
            targets[binding.strip().split(" as ")[-1]] = path
    tags = defaultdict(list)
    pictures = []
    text = FENCES.sub("", source)
    for m in MARKDOWN_IMAGE.finditer(text):
        pictures.append((m.start(), " ".join(words(m[1])), m[2], "Markdown"))
    for m in re.finditer(r"<([A-Za-z_$][\w.$:-]*)\b", text):
        end = balanced(text, m.end(), ">")
        if end <= m.end():
            continue
        raw = text[m.start():end]
        attrs = {a[1]: next(v for v in a.groups()[1:] if v is not None) for a in PROP.finditer(raw)}
        tags[m[1]].append((raw, attrs))
        if m[1] not in IMG or (m[1] == "Frame" and "src" not in attrs):
            continue
        url = attrs.get("src", attrs.get("srcLight", ""))
        if binding := re.search(r"""\b(?:src|img)\s*=\s*\{\s*([\w$]+)\s*\}""", raw):
            url = targets.get(binding[1], "")
        if call := re.search(r"""useBaseUrl\(\s*['"]([^'"]+)""", raw):
            url = "/" + call[1].lstrip("/")
        pictures.append((m.start(), " ".join(words(attrs.get("alt", ""))), url, m[1]))
    return tags, sorted(pictures), targets


def picture_causes(root, page, article, pictures):
    # Pair repeated alternative text by occurrence. If every picture is there,
    # a prior word or caption may have moved the ordered match past it.
    loaded = Counter(" ".join(words(x.get("alt", ""))) for x in article.xpath(".//img"))
    result = set()
    for _, alt, url, tag in pictures:
        if loaded[alt]:
            loaded[alt] -= 1
        else:
            result.add((tag, location(root, page, url) if url else "unknown"))
    return result or {("Imported or order", "unknown")}


def component_causes(root, page, article, tags, targets, pictures):
    result = set()
    for element in article.xpath(".//small/span"):
        txt = element.text_content().strip()
        if txt.startswith("Missing "):
            path = txt[8:]
            name = next((n for n, v in targets.items() if v == path), None)
            kind = "Markdown import" if name else "@include" if "Include" not in tags else "Include"
            result.add((kind, location(root, page, path)))
            continue
        if "unavailable" not in txt:
            continue
        prefix = txt.split(" · ")[0].partition(" unavailable")[0].strip()
        name = next((t for t in tags if t.lower() == prefix.lower().replace(" ", "")), txt.split()[0])
        if prefix == "Interactive example":
            name = next((t for t in ("Demo", "ComponentPreview", "LivePreview", "CodeSandbox",
                                      "InteractiveExample", "Play", "SandpackEmbed") if t in tags), name)
        aliases = {"Embedded content": "iframe", "YouTube video": "YouTube", "Thread simulation": "ThreadingSimulation",
                   "Prompt": "PromptCta", "API details": "ApiMeta", "Verification steps": "LogVerify",
                   "Troubleshooting steps": "LogTroubleshooting"}
        if aliases.get(prefix) in tags:
            name = aliases[prefix]
        if name in IMG:
            result.update((name, reason) for _, reason in pictures)
            continue
        reason = "unknown"
        if name in LIVE:
            reason = "runtime"
        elif name in tags:
            for raw, attrs in tags[name]:
                if name in ("Snippet", "CollapsibleCode") and (m := re.search(r"(?:source|src)=\{(\w+)\}", raw)):
                    reason = location(root, page, targets.get(m[1], ""))
                    break
                if name == "$Partial" and "path" in attrs:
                    reason = location(root, page, "/_partials/" + attrs["path"])
                    break
                if re.search(r"\b(?:models|parameters|content|groups|command|npm|bundleMode)=\{\s*[\[{]", raw):
                    reason = "local"
                    break
                if attrs.keys() & {"title", "caption", "label", "name", "description", "addedVersion", "command", "link", "text", "href"}:
                    reason = "local"
                    break
                if name == "ExampleCard" and re.search(r"""\btitle:\s*['"]""", raw):
                    reason = "local"
                    break
                if name == "PlatformTable" and re.search(r"\b\w+=\{(?:true|false)\}", raw):
                    reason = "local"
                    break
                if name in GENERATED and reason == "unknown":
                    reason = "runtime"
        if reason == "unknown" and name in targets:
            reason = location(root, page, targets[name])
        if reason == "unknown" and name in ICON:
            reason = "local"
        result.add((name, reason))
    if article.xpath('.//*[@role="img" and @aria-label="Picture unavailable"]'):
        result.update(("Picture", reason) for _, reason in pictures)
    return result or {("Other label", "unknown")}


def classify(root, page, source, data, flags):
    result = {}
    if not flags:
        return result
    article = html.fromstring(data, parser=html.HTMLParser(encoding="utf-8", huge_tree=True, no_network=True)).xpath("//article")[0]
    for node in article.xpath(".//details[not(@open)]"):
        node.drop_tree()
    tags, pics, targets = references(source)
    missing = picture_causes(root, page, article, pics)
    if "picture" in flags:
        result["picture"] = sorted(missing)
    if "unavailable" in flags:
        result["unavailable"] = sorted(component_causes(root, page, article, tags, targets, missing))
    if "live" in flags:
        result["live"] = sorted({value for key, value in read_source(source, page, root) if key == "live"})
    return result


def check(row):
    _, repo, rev, path, blob = row
    project = root / repo
    page = project / path
    assert page.resolve() == page and page.is_relative_to(project)
    raw = page.read_bytes()
    assert sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == blob
    with TemporaryDirectory() as d:
        out = Path(d) / "article.html"
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=d, SIMPLEMD_BLOOD_EDIT_ONLY=str(project))
        start = monotonic()
        details = {}
        try:
            run = subprocess.run([binary, "--headless-render", page, out, "--html"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=5, env=env)
            elapsed = monotonic() - start
            if run.returncode:
                misses = {"crash" if run.returncode < 0 else "error": run.returncode}
            else:
                data = out.read_bytes()
                misses = inspect(raw.decode(), data, page, project)
                if run.stderr:
                    misses["diagnostic"] = "stderr"
                details = classify(project, page, raw.decode(), data, misses)
                if args.articles and misses:
                    (args.output / blob).write_bytes(re.sub(rb"data:image/png;base64,[A-Za-z0-9+/=]+", b"data:image/png;base64,", data))
        except subprocess.TimeoutExpired:
            elapsed = monotonic() - start
            misses = {"timeout": 5}
        if elapsed > 1:
            misses["slow"] = round(elapsed, 4)
        if page.read_bytes() != raw:
            raise RuntimeError("source changed")
        return dict(repo=repo, file=path, blob=blob, ms=round(elapsed * 1000, 2), misses=misses, details=details)


def causes(results):
    totals = summarize(results)
    names = defaultdict(lambda: [0, set()])
    for key in ("unavailable", "picture"):
        counts = Counter()
        for r in results:
            items = r["details"].get(key, [])
            if not items:
                continue
            reasons = {reason for _, reason in items}
            counts[next(iter(reasons)) if len(reasons) == 1 else "mixed"] += 1
            for name, reason in items:
                record = names[key, name, reason]
                record[0] += 1
                record[1].add(r["repo"])
        assert sum(counts.values()) == totals["flags"].get(key, 0)
        totals[key] = counts
    # Exclude only pages where every unresolved item is a tracked omission.
    # Any independent flag, including an unverified import, retains the page.
    totals["omitted_only"] = sum(
        bool(r["misses"]) and r["misses"].keys() <= {"unavailable", "picture"} and
        {reason for items in r["details"].values() for _, reason in items} == {"omitted"} and
        all(name in {"Markdown", "Markdown import", "img", "Image", "ThemedImage", "Picture", "Include", "@include"}
            for items in r["details"].values() for name, _ in items)
        for r in results)
    return totals, names


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("split", choices=["open", "held"])
    ap.add_argument("binary", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--articles", action="store_true")
    args = ap.parse_args()
    if args.split == "held" and args.articles:
        ap.error("held projects produce totals only")
    root, binary = args.root.resolve(), args.binary.resolve(strict=True)
    manifest = root / "pages.tsv"
    rows = [s.split("\t") for s in manifest.read_text().splitlines() if s.startswith(args.split + "\t")]
    assert len(rows) == len({r[-1] for r in rows})
    args.output.mkdir(parents=True)
    print("load", os.getloadavg(), flush=True)
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(check, rows))
    totals, names = causes(results)
    if args.split == "open":
        with (args.output / "results.jsonl").open("x") as f:
            for result in results:
                print(json.dumps(result, ensure_ascii=False), file=f)
        with (args.output / "components.tsv").open("x") as f:
            print("flag", "component", "reason", "pages", "projects", sep="\t", file=f)
            for key, (count, repos) in sorted(names.items(), key=lambda kv: (-kv[1][0], kv[0])):
                print(*key, count, len(repos), sep="\t", file=f)
    totals.update(manifest=sha256(manifest.read_bytes()).hexdigest(), binary=sha256(binary.read_bytes()).hexdigest())
    receipt = json.dumps(totals, indent=2)
    (args.output / "totals.json").write_text(receipt + "\n")
    print(receipt)
