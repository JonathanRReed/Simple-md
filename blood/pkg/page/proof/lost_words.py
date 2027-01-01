"""Compare source occurrences against a headless HTML export, independently of Blood.

Run with Python 3.10+ and lxml. The two roots are many_projects.py checkouts.
"""
import argparse
import csv
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1
from html import unescape as decode_entity
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from lxml import html
from content import FENCE, VISIBLE, PROP, PAIRS, balanced
from content2 import ANSI_RE, VALID_ESM_LINE_RE, captions2, words2, _emoji_table


def blob(raw):
    return sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def pages(roots):
    seen = set()
    for root in roots:
        for line in (root / "pages.tsv").read_text().splitlines():
            split, repo, rev, name, key = line.split("\t")
            yield split, root / repo, name, key
    # Same pinned projects and size limits as many_projects, all distinct .md blobs.
    for root in roots:
        repos = {line.split("\t")[1] for line in (root / "pages.tsv").read_text().splitlines()}
        for repo in sorted(repos):
            project = root / repo
            for path in sorted(project.rglob("*.md")):
                if ".git" in path.parts or path.resolve() != path or not path.is_file():
                    continue
                if not 450 <= path.stat().st_size <= 16000:
                    continue
                raw = path.read_bytes()
                key = blob(raw)
                if key in seen or b"\0" in raw:
                    continue
                try:
                    raw.decode()
                except UnicodeDecodeError:
                    continue
                seen.add(key)
                yield "md", project, str(path.relative_to(project)), key


def render(binary, project, name, key):
    path = project / name
    if path.resolve() != path or not path.is_relative_to(project) or blob(path.read_bytes()) != key:
        raise ValueError(path)
    with TemporaryDirectory() as d:
        out = Path(d) / "article.html"
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=d, SIMPLEMD_BLOOD_EDIT_ONLY=str(project))
        subprocess.run([binary, "--headless-render", path, out, "--html"], timeout=10,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True, env=env)
        return out.read_bytes()


# Use only the independent Python proof helpers. No parser events, site code or MDX runtime.


HTML = set("""
a abbr address area article aside audio b base bdi bdo blockquote body br button canvas caption
cite code col colgroup data datalist dd del details dfn dialog div dl dt em embed fieldset
figcaption figure footer form h1 h2 h3 h4 h5 h6 head header hgroup hr html i iframe img input
ins kbd label legend li link main map mark menu meta meter nav noscript object ol optgroup option
output p param picture pre progress q rp rt ruby s samp script search section select slot small
source span strong style sub summary sup table tbody td template textarea tfoot th thead time
title tr track u ul var video wbr center font strike svg path g rect circle line use defs
polygon polyline ellipse stop text tspan symbol math mrow mi mo mn mtext
""".split())
FIELDS = VISIBLE | {"alt", "desc", "subtitle", "heading", "children", "placeholder", "code"}
# URLs are single units. Don't let a second URL with the same words pay for the first.
ADDRESS = re.compile(r"""(?:https?://(?:\([^\s()<>]*\)|[^\s()<>"'\x60‘’“”])+|(?<![\w.+%-])[\w.+%-]+@[\w.-]+\.[a-z]+)""", re.I)
TOKEN = re.compile(
    FENCE.pattern.removeprefix("(?m)") +
    r"|(?<!\\)\x60+|<!--|\{/\*|(?<!\\)<(?:https?://|[\w.+%-]+@)[^\s<>]+>"
    r"|</?[A-Za-z$][\w.$:-]*(?=[\s/>])|(?<!\\)\{#[\w.-]+\}"
    r"""|^ {0,3}\[(?!\^)[^\]\n]+\]:[ \t]*(?:\n[ \t]*)?\S[^\n]*(?:\n[ \t]+(?:"[^"\n]*"|'[^'\n]*'))?$"""
    r"|(?<!\\)!?\[(?:[^\[\]]|\[[^\]]*\])*\](?:\(|\[)"
    r"|^(?:import|export)[ \t]+|^@include[ \t]+[^\n]+"
    r"|^(?:[ \t]*>[ \t]?)*[ \t]*(?:\d+[.)][ \t]+|:::[\w-]*)"
    r"|(?<=- )\[[xX ]\](?= )|\[\^[^\]\n]+\]", re.M)
MDX = re.compile(TOKEN.pattern + r"|(?<!\\)\{", re.M)
FRONT = re.compile(r"---[ \t]*\n.*?^---[ \t]*$", re.M | re.S)


def unescape(text):
    # HTML's permissive decoder otherwise turns URL parameters like &region into ®ion.
    return re.sub(r"&(?:#\d+|#[xX][\da-fA-F]+|\w+);", lambda m: decode_entity(m[0]), text)


def units(text):
    pos = 0
    for m in ADDRESS.finditer(text):
        yield from words2(text[pos:m.start()])
        value = m[0].rstrip(".,;:!?。。，、！？”】」*~")
        for a, b in ("()", "[]", "{}"):
            while value.endswith(b) and value.count(b) > value.count(a):
                value = value[:-1]
        yield value
        pos = m.end()
    yield from words2(text[pos:])


def captions(info):
    # Quoted search strings, brace options and arrays of dependency paths are
    # highlighter inputs. Keep explicit titles and plain tab captions.
    info = re.sub(r'\b[\w-]+=\{\{.*?\}\}|\b[\w-]+=\{.*?\}', ' ', info)
    if not re.search(r"(?:^|[\s{])(?:tabTitle|title|file[Nn]ame|file|caption)\s*[:=]", info):
        info = re.sub(r"""(?<!\S)(?:"[^"]*"|'[^']*')[\d,]*""", " ", info)
    info = re.sub(r"(?<!\S)(?:wide|ts2js|runnable|sketch|import\.meta\.vitest)(?=\s|$)", " ", info)
    yield from (name for name in captions2(info) if name)


def declaration(s, pos):
    # Skip balanced JS in actual imports and exports, never ordinary "import this" prose.
    while pos < len(s) and s[pos] != "\n":
        c = s[pos]
        pos += 1
        if c in "'\"`" or c in PAIRS:
            pos = balanced(s, pos, PAIRS.get(c, c))
    return pos


def source(s, mdx=True, offset=0):
    """Yield (line, role, word). Syntax skips below never consult the rendered page."""
    def emit(at, kind, text):
        if kind not in ("code", "inline"):
            text = re.sub(r"\\([&(){}_\[\]])", r"\1", text)
        if kind == "text":
            text = re.sub(r"(?<!\w)_([^_\n]*https?://[^\s<>]+)_(?!\w)", r"\1", text)
        line = offset + s.count("\n", 0, at) + 1
        for i, value in enumerate(text.split("\n")):
            for word in units(value):
                yield line + i, kind, word

    pos = 0
    # Metadata belongs to the properties panel, not the reading text.
    if not offset and (front := FRONT.match(s)):
        pos = front.end()
    token = MDX if mdx else TOKEN
    while m := token.search(s, pos):
        yield from emit(pos, "text", unescape(s[pos:m.start()]))
        t = m[0]
        pos = m.end()
        if (f := FENCE.fullmatch(t)) and f[2] in f[3] and f[2][0] == "`":
            # Backticks in the info string make this an inline span.
            yield from emit(m.start(), "inline", f[3])
        elif f:
            # Highlighting options and language IDs are controls. Keep captions and code.
            stop = re.compile(r"^(?:[ \t]*>[ \t]?)*[ \t]*" + f[2][0] +
                              "{%d,}[ \t]*$" % len(f[2]), re.M).search(s, pos)
            for caption in captions(f[3]):
                yield from emit(m.start(), "caption", caption)
            yield from emit(pos, "code", ANSI_RE.sub("", s[pos:stop.start() if stop else len(s)]))
            pos = stop.end() if stop else len(s)
        elif t.startswith("`"):
            close = re.compile(r"(?<!\x60)" + t + r"(?!\x60)").search(s, pos)
            if close and "\n\n" not in s[pos:close.start()] and "\n|" not in s[pos:close.start()]:
                yield from emit(pos, "inline", s[pos:close.start()])
                pos = close.end()
        elif t in ("<!--", "{/*"):
            # Comments are instructions to authors. Only skip closed comments.
            close = "-->" if t == "<!--" else "*/}"
            end = s.find(close, pos)
            if end >= 0 and (mdx or t == "<!--"):
                pos = end + len(close)
        elif t.startswith(("import ", "export ", "import\t", "export\t")):
            if VALID_ESM_LINE_RE.match(s[m.start():]):
                pos = declaration(s, pos)
            else:
                yield from emit(m.start(), "text", t)
        elif t.startswith("<") and t.endswith(">"):
            yield from emit(m.start(), "angle-address", unescape(t[1:-1]))
        elif t.startswith("<"):
            end = balanced(s, pos, ">")
            name = t.lstrip("</")
            if end == pos:
                yield from emit(m.start(), "text", t)
                continue
            tag = s[m.start():end]
            pos = end
            if t.startswith("</"):
                continue
            if name.lower() in ("head", "script", "style") and not tag.endswith("/>"):
                # Raw metadata, scripts and styles don't produce reader text.
                close = re.search(rf"</{name}\s*>", s[pos:], re.I)
                if close:
                    pos += close.end()
                continue
            # An unmatched bare unknown name can be a type or a CLI argument.
            if (name.lower() not in HTML and re.fullmatch(r"<[\w.:-]+(?: +[\w.-]+)*>", tag) and
                    not re.search(rf"</{re.escape(name)}\s*>", s[pos:])):
                yield from emit(m.start(), "angle-name", tag)
            # Tag syntax, styling and computed bindings are implementation details.
            for prop in PROP.finditer(tag):
                key = prop[1]
                value = unescape(next(v for v in prop.groups()[1:] if v is not None))
                if key == "name" and name.endswith(("File", "Folder")):
                    yield from emit(m.start() + prop.start(), "filename", value)
                elif key in FIELDS:
                    role = "label" if key in ("heading", "label", "tabTitle") else (
                        "alt" if key == "alt" else "title/field")
                    yield from emit(m.start() + prop.start(), role, value)
                elif (key in ("href", "link", "url") and name != "link"
                      and not re.search(r"\$\{", value) and ADDRESS.fullmatch(value)
                      and not s.startswith(value + "</", end)):
                    yield from emit(m.start() + prop.start(), "destination", value)
        elif t == "{" and mdx:
            # Expressions are programs. Literal strings, including numbers, are content.
            end = balanced(s, pos, "}")
            if end > pos:
                body = s[pos:end-1].strip()
                if len(body) >= 2 and body[0] in "'\"`" and body[-1] == body[0]:
                    yield from emit(pos, "literal", body[1:-1])
                elif body.isnumeric():
                    yield from emit(pos, "literal", body)
                pos = end
        elif t.endswith(("](", "][")):
            label = t[t.index("[")+1:-2]
            if "![" in label or "<" in label:
                yield from source(label, mdx, offset + s.count("\n", 0, m.start()))
            else:
                yield from emit(m.start(), "alt" if t.startswith("!") else "link", unescape(label))
            end = balanced(s, pos, PAIRS[t[-1]])
            # Reference IDs, local routing paths and image fetch paths aren't text.
            # The export exposes external hrefs only. Image data is embedded as bytes.
            if end > pos and t.endswith("(") and not t.startswith("!"):
                target = s[pos:end-1].strip()
                addr = re.match(r"<?(https?://[^\s>]+)>?", target, re.I)
                if addr and unescape(label).strip("` *_") != addr[1]:
                    yield from emit(pos, "destination", unescape(addr[1].replace("\\&", "&")))
            pos = end
        # Other tokens are reference definitions, footnote IDs, ordered-list counters,
        # task boxes, heading anchors, include paths and directive delimiters.
    yield from emit(pos, "text", unescape(s[pos:]))


def article(data, metadata):
    parser = html.HTMLParser(encoding="utf-8", huge_tree=True, no_network=True)
    body, = html.fromstring(data, parser=parser).xpath("descendant-or-self::article")
    if metadata and len(body) and body[0].tag == "table" and body[0].find("tr/th") is not None:
        body.remove(body[0])
    # Tokenize a highlighted pre as a whole. Its nested spans can split identifiers.
    # Count folded source and diagnostic text, never a second copy in aria-label.
    def visit(node):
        if not isinstance(node.tag, str) or node.tag in ("script", "style", "math", "svg"):
            return
        if node.tag == "pre":
            yield ANSI_RE.sub("", node.text_content())
            return
        if node.tag == "img":
            yield node.get("alt", "")
        if node.tag == "a":
            address = node.get("href", "").removeprefix("mailto:")
            if address and not address.startswith("#") and address != node.text_content().strip():
                yield address
        if node.text:
            yield node.text
        for child in node:
            yield from visit(child)
            if child.tail:
                yield child.tail

    generated = set()
    for small in body.iter("small"):
        label = small.text_content()
        if "unavailable" in label:
            generated.update(words2(label.partition("unavailable")[0]))
    for strong in body.iter("strong"):
        if m := re.match(r"Line (\d+):", strong.text_content()):
            generated.add(m[1])
        if m := re.match(r"(\d+)\. ", strong.text_content()):
            generated.add(m[1])
    return " ".join(visit(body)), generated


LABELS = set("""imports and exports unavailable offline picture missing expression line unclosed
jsx tag note warning tip important caution danger info details code example component source
preview interactive unsupported live demo file group tabs tab steps step link card video
installation command install packages api description fragment error invalid syntax
properties zoom image collapsible cards table of contents result reference""".split())


def check(raw, data, mdx=True):
    s = raw.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    shown, generated = article(data, FRONT.match(s))
    # Autolinking can leave a closing quote entity stuck to a readable URL.
    shown = re.sub(r"""(https?://[^\s<>"]+?)&#(?:39|34)(?=\s*;)""", r"\1", shown)
    available = Counter(units(shown))
    # A rendered emoji can stand in for one shortcode. Never erase an unmatched
    # shortcode just because its name exists in the table.
    for name in set(re.findall(r":([a-z0-9_+-]+):", s)):
        glyph = _emoji_table().get(name)
        if glyph:
            for word in words2(name):
                available[word] += min(s.count(":" + name + ":"), shown.count(glyph))
    expected = list(source(s, mdx))
    need = Counter(word for _, _, word in expected)
    # Adjacent elements sometimes export as one token (e.g. two table terms
    # RGB and 225 become RGB225). Only split exact adjacent source pairs.
    for left, right in zip(expected, expected[1:]):
        a, b = left[2], right[2]
        if ((available[a] < need[a] or available[b] < need[b]) and
                available[a+b] > need[a+b] and a.isalnum() and b.isalnum()):
            available[a+b] -= 1
            available.update([a, b])
    lost = []
    # Spend counts on prose first so a missing caption repeated in the body
    # points to the likely source. Repeated words still have ambiguous locations.
    secondary = {"title/field", "filename", "caption", "angle-address", "angle-name", "destination"}
    def priority(item):
        return 2 if item[1] in secondary or item[1] == "label" else int(item[1] == "alt")

    for line, kind, word in sorted(expected, key=priority):
        if available[word]:
            available[word] -= 1
        else:
            lost.append((line, kind, word))
    # Reverse check is deliberately presence-only. Folded markup and transclusions
    # can repeat words or introduce legitimate text from other files.
    extra = {w for w, n in available.items() if n and ("://" not in w or w not in s)}
    extra -= set(units(unescape(s))) | set(words2(unescape(s))) | LABELS | generated
    return sorted(lost), sorted(extra)



def audit(job, binary):
    split, project, name, key = job
    raw = (project / name).read_text()
    data = render(binary, project, name, key)
    lost, extra = check(raw, data, split != "md")
    rows = []
    for line, role, word in lost:
        rows.append(("lost", role, line, word))
    rows.extend(("extra", "candidate", "", word) for word in extra)
    return rows


def over(counts, limits):
    """Kinds lost on more pages than allowed. A kind without a limit may not be lost at all. The pages must be the same."""
    allowed = {(split, kind): int(n) for split, kind, n in map(str.split, limits.splitlines())}
    splits = {split for split, kind in allowed}
    worse = [f"{split}: {counts[split, 'pages']} pages, expected {allowed[split, 'pages']}"
             for split in sorted(splits) if counts[split, "pages"] != allowed[split, "pages"]]
    for (split, kind), n in sorted(counts.items()):
        if split in splits and kind not in ("pages", "extra") and n > allowed.get((split, kind), 0):
            worse.append(f"{split} {kind}: {n} pages, at most {allowed.get((split, kind), 0)}")
    return worse


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("binary", type=Path)
    ap.add_argument("open", type=Path)
    ap.add_argument("held", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("-j", type=int, default=4)
    ap.add_argument("--limits", type=Path, help="lost_words.limits: no kind may be lost on more pages than there")
    args = ap.parse_args()
    jobs = list(pages([args.open.resolve(), args.held.resolve()]))
    counts = Counter()
    with args.output.open("x", encoding="utf8", newline="") as out, ThreadPoolExecutor(args.j) as pool:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(("split", "project", "file", "blob", "direction", "kind", "line", "word"))
        def run(job):
            try:
                return audit(job, args.binary.resolve())
            except (subprocess.SubprocessError, OSError, ValueError) as e:
                return [("error", type(e).__name__, "", str(e))]

        for job, rows in zip(jobs, pool.map(run, jobs)):
            split, project, name, key = job
            for row in rows:
                writer.writerow((split, "/".join(project.parts[-2:]), name, key, *row))
            counts[split, "pages"] += 1
            for kind in {r[1] for r in rows if r[0] == "lost"}:
                counts[split, kind] += 1
            for direction in {r[0] for r in rows}:
                counts[split, direction] += 1
    for k, n in sorted(counts.items()):
        print(*k, n)
    if any(direction == "error" for split, direction in counts):
        raise SystemExit("Incomplete scan. See error rows.")
    if args.limits and (worse := over(counts, args.limits.read_text())):
        raise SystemExit("\n".join(worse))


if __name__ == "__main__":
    main()
