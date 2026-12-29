"""Independent source and visible article readers. Never import or evaluate MDX."""
from bisect import bisect_left
from collections import defaultdict
from html import unescape
from pathlib import Path
import os
import re
import unicodedata

from lxml import html


def words(value):
    # No word boundaries around bold text or links in many translated guides.
    value = unicodedata.normalize("NFC", value).casefold()
    return re.findall(r"[\u3040-\u30ff\u3400-\u9fff]|[^\W_\u3040-\u30ff\u3400-\u9fff]+", value)


def label(value, kind="word"):
    return [(kind, w) for w in words(unescape(value))]


def captions(info):
    """Keep literal titles and bare tab names. Ignore highlighting options."""
    lang, _, meta = info.strip().replace("\t", " ").partition(" ")
    if "=" in lang:
        lang, meta = "", info
    elif ":" in lang:
        lang, name = lang.split(":", 1)
        yield name
    if re.search(r"\blive(?:=true)?(?:\s|$)", meta):
        yield None
    pattern = r"""(tabTitle|title|file[Nn]ame|file|caption)\s*[:=]\s*("[^"]*"|'[^']*'|[^\s,}]+)|\[([^\]!][^\]]*)\]"""
    names = []
    for m in re.finditer(pattern, meta):
        name = (m[2] or m[3]).strip("'\"")
        if not name.startswith("{"):
            names.insert(0 if m[1] == "tabTitle" else len(names), name)
    if names:
        yield from (name for name in names if name.casefold() != lang.casefold())
        return
    # Expressive Code quotes highlight matching text inside the fence.
    if re.match(r"""(?:["'].*["']|/.*?/|(?:ins|del|mark)=|oxfmt:|config-tabs|hideClipboard)""", meta.lstrip()):
        return
    bare = re.sub(r"""\{[^}]*\}|\S+=("[^"]*"|'[^']*'|\S+)|\b(?:(?:npm|npx)2yarn|showLineNumbers|copy|wrap|twoslash|no-transpile|no-line-numbers|diff|editable|focus|no-copy|highlight|lineNumbers|live)\b""", "", meta).strip()
    if bare and not bare.startswith("/") and bare.casefold() != lang.casefold() and re.match(r"""[\w./@"']""", bare):
        yield bare


FENCE = re.compile(r"(?m)^((?:[ \t]*>[ \t]?)*[ \t]*)(`{3,}|~{3,})([^\n]*)\n")
TOKEN = re.compile(
    r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*(?:`{3,}|~{3,})[^\n]*\n"
    r"""|^@include[ \t]+["'][^"'\n]+["'][ \t]*$|<https?://[^>\s]+>"""
    r"|<!--|\{/\*|(?<!\\)\{|(?:</?[a-zA-Z][\w.:-]*(?=[\s/>]))"
    r"|(?<!\\)`+|!?\[(?:[^\[\]]|\[[^\]]*\])*\](?:\(|\[)"
    r"|^(?:import|export)\s+|^ {0,3}\[[^\]\n]+\]:[ \t]+.*$"
    r"|^\s*\d+[.)][ \t]+|^\s*:::[\w-]*")
PROP = re.compile(r"""\b([\w-]+)\s*=\s*\{?\s*(?:"([^"]*)"|'([^']*)'|`([^`]*)`)""")
VISIBLE = {"title", "label", "caption", "description", "text", "teaser", "summary", "command",
           "filename", "fileName", "tabTitle", "version", "authorName", "supportingText"}
PAIRS = {"{": "}", "[": "]", "(": ")"}


def balanced(s, start, close):
    stack = [close]
    i = start
    while i < len(s):
        ch = s[i]
        i += 1
        if ch == "\\":
            i += 1
        elif ch == stack[-1]:
            stack.pop()
            if not stack:
                return i
        elif stack[-1] not in "'\"`":
            if ch in "'\"`" and close != ")":
                stack.append(ch)
            elif ch in PAIRS:
                stack.append(PAIRS[ch])
    return start


def read_source(s, page=None, root=None, depth=0, budget=None):
    """Yield one ordered stream. Treat fenced text and inline code as opaque."""
    if budget is None:
        budget = [24, 524288]
    s = s.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    front = re.match(r"---[ \t]*\n(.*?)^---[ \t]*$", s, re.M | re.S)
    pos = 0
    if front:
        yield from label(front[1], "metadata")
        pos = front.end()
    imports = {}
    while m := TOKEN.search(s, pos):
        yield from label(s[pos:m.start()])
        token = m[0]
        pos = m.end()
        if f := FENCE.fullmatch(token):
            end = re.compile(r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*" + f[2][0] + "{%d,}[ \t]*$" % len(f[2])).search(s, pos)
            for name in captions(f[3]):
                if name is None:
                    yield "live", "example"
                else:
                    yield from label(name, "caption")
            for line in s[pos:end.start() if end else len(s)].splitlines():
                if ">" in f[1]:
                    line = re.sub(r"^(?:[ \t]*>[ \t]?)+", "", line, count=1)
                if line.strip():
                    yield "code", line.strip()
            pos = end.end() if end else len(s)
        elif token.startswith("`"):
            end = s.find(token, pos)
            if end >= 0 and "\n\n" not in s[pos:end]:
                yield from (("inline", w) for w in words(s[pos:end]))
                pos = end + len(token)
        elif token in ("<!--", "{/*"):
            close = "-->" if token == "<!--" else "*/}"
            end = s.find(close, pos)
            if end >= 0:
                pos = end + len(close)
        elif token.startswith(("import", "export")):
            # A declaration ends at a blank line, or at the end of a balanced line.
            while pos < len(s) and s[pos] != "\n":
                ch = s[pos]
                pos += 1
                if ch in PAIRS or ch in "'\"`":
                    pos = balanced(s, pos, PAIRS.get(ch, ch))
            declaration = s[m.start():pos]
            imp = re.match(r"""import\s+(\w+)\s+from\s+["']([^"']+\.mdx?)["']""", declaration)
            if imp:
                imports[imp[1]] = imp[2]
        elif token.startswith("@include"):
            yield from include(page, root, token[8:].strip()[1:-1], "include", depth, budget)
        elif token.startswith("<http"):
            yield from label(token[1:-1], "link")
        elif token.startswith("<"):
            pos = balanced(s, pos, ">")
            tag = s[m.start():pos]
            name = token[1:]
            props = {a[1]: next(v for v in a.groups()[1:] if v is not None) for a in PROP.finditer(tag)}
            if name in ("img", "Image") or (name == "Frame" and "src" in props):
                yield "picture", " ".join(words(unescape(props.get("alt", ""))))
            if name in ("iframe", "video", "Video", "Stackblitz", "Playground", "Demo", "Gated", "ComponentPreview",
                        "ExampleTabs", "SnackInline", "LivePreview", "CodeSandbox", "RulePlaygroundLink"):
                yield "live", name
            if name in ("APIInstallSection", "InstallPackages", "APISection"):
                yield "generated", name
            if name in imports:
                yield from include(page, root, imports[name], "import", depth, budget)
            if name in ("Include", "CodeSnippet", "CodeSnippets", "Snippet"):
                path = next((props[k] for k in ("path", "src", "file", "name") if k in props), "")
                if path.endswith((".md", ".mdx")) or (name == "Include" and path):
                    yield from include(page, root, path, "include" if name == "Include" else "snippet", depth, budget)
            fields = VISIBLE.copy()
            if name in ("ParamField", "ResponseField", "Property", "APIMethod"):
                fields.update(("name", "body", "path", "query", "header", "type", "default", "defaultValue"))
            if name == "Icon":
                fields.update(("name", "icon"))
            if name.endswith(("File", "Folder")):
                fields.add("name")
            for key, value in props.items():
                if key in fields:
                    yield from label(value, "property")
            if name in ("Code", "CodeBlock", "Snippet") and "code" in props:
                for line in props["code"].splitlines():
                    if line.strip():
                        yield "code", line.strip()
        elif token == "{":
            stop = balanced(s, pos, "}")
            body = s[pos:stop-1].strip()
            if stop > pos and len(body) >= 2 and body[0] in "'\"`" and body[-1] == body[0]:
                yield from label(body[1:-1])
            pos = stop
        elif token.endswith(("](", "][")):
            text = token[token.index("[")+1:-2]
            if token.startswith("!"):
                yield "picture", " ".join(words(unescape(text)))
            elif "![" in text:
                yield from read_source(text)
            else:
                yield from label(text, "link")
            pos = balanced(s, pos, PAIRS[token[-1]])
    yield from label(s[pos:])


def include(page, root, name, kind, depth, budget):
    if page and root and depth < 4 and budget[0] > 0:
        budget[0] -= 1
        child = resolve(page, root, name, kind)
        if child and child.stat().st_size <= budget[1]:
            budget[1] -= child.stat().st_size
            yield from read_source(child.read_text(errors="replace"), child, root, depth + 1, budget)
            return
    yield "import", name


def resolve(page, root, name, kind):
    # Only literal Markdown imports below this checkout, without following links.
    folders = [page.parent]
    if name.startswith("/"):
        folders = [p for p in page.parents if p.is_relative_to(root)]
    elif kind == "include":
        name = name.removeprefix("@global/")
        if not name.endswith((".mdx", ".md")):
            name += ".mdx"
        folders.extend([root / p for p in ("includes", "docs/includes", "docs/content/partials", "website/content/partials", "docs", "")])
    elif kind == "snippet":
        folders.extend([root / "docs/_snippets", root / "_snippets"])
    elif not name.startswith("."):
        return None
    for folder in folders:
        if "\x00" in name or len(os.fsencode(name)) > 1024:
            return None
        child = Path(os.path.normpath(folder / name.lstrip("/")))
        if child.is_relative_to(root) and child.is_file() and child.resolve() == child and child.stat().st_size <= 131072:
            return child


def article_events(element, inline=False):
    if element.tag == "pre":
        for line in element.text_content().splitlines():
            if line.strip():
                yield "code", line.strip()
        return
    if element.tag == "img":
        if element.get("src", "").startswith("data:image/png;base64,"):
            yield "picture", " ".join(words(element.get("alt", "")))
        return
    inline = inline or element.tag == "code"
    if element.text:
        yield ("inline" if inline else "text"), element.text
    for child in element:
        if child.tag != "details" or "open" in child.attrib:
            yield from article_events(child, inline)
        if child.tail:
            yield ("inline" if inline else "text"), child.tail


def inspect(source, article, page=None, root=None):
    expected = list(read_source(source, page, root))
    tree = html.fromstring(article, parser=html.HTMLParser(encoding="utf-8", huge_tree=True, no_network=True))
    [body] = tree.xpath("descendant-or-self::article")
    locations = defaultdict(list)
    visible = []
    index = 0
    for kind, value in article_events(body):
        if kind == "text":
            visible.append(value)
        if kind in ("code", "picture"):
            locations[kind, value].append(index)
            if kind == "picture" and value:
                locations[kind, ""].append(index)
            index += 1
        else:
            for word in words(value):
                locations["text", word].append(index)
                index += 1
    misses = {}
    pos = 0
    for kind, value in expected:
        if kind in ("live", "import", "generated"):
            misses.setdefault(kind, value)
            continue
        key = kind if kind in ("code", "picture") else "text"
        hits = locations[key, value]
        at = bisect_left(hits, pos)
        if at == len(hits):
            misses.setdefault(kind, value[:80])
        else:
            pos = hits[at] + 1
    text = " ".join(visible)
    for kind, pattern in [
        ("diagnostic", r"\bLine \d+:"),
        ("unavailable", r"\bunavailable\b|\bMissing (?:[./@]|\S+\.\w+)"),
        ("raw tag", r"</?[A-Za-z][\w.:_-]*(?:\s+[^<>]{0,150})?/?>"),
        ("braces", r"[{}]"),
    ]:
        if match := re.search(pattern, text):
            if kind != "unavailable" or text.count(match[0]) > source.count(match[0]):
                misses[kind] = match[0]
    return misses
