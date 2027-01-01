"""Repaired MDX scorer beside frozen content.py. Never import or evaluate MDX."""
from bisect import bisect_left
from collections import defaultdict
from functools import lru_cache
from html import unescape
from pathlib import Path
import os
import re
import unicodedata

from lxml import html

import content
from content import FENCE, PAIRS, PROP, VISIBLE, balanced


ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
DATA_IMAGE_RE = re.compile(r"^data:image/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/=]+$")
INLINE_TAG_RE = re.compile(r"</?[A-Za-z$][\w.:$-]*(?:\s+[^<>]*)?/?>")
EMOJI_SHORTCODE_RE = re.compile(r":([a-z0-9_+-]+):")
RAW_TAG_RE = re.compile(r"</?[A-Za-z][\w.:_-]*(?:\s+[^<>]{0,150})?/?>")

TOKEN2 = re.compile(
    r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*(?:`{3,}|~{3,})[^\n]*\n"
    r"""|^@include[ \t]+["'][^"'\n]+["'][ \t]*$|<https?://[^>\s]+>"""
    r"|<!--|\{/\*|(?<!\\)\{|(?:</?[a-zA-Z$][\w.:$-]*(?=[\s/>]))"
    r"|(?<!\\)`+|!?\[(?:[^\[\]]|\[[^\]]*\])*\](?:\(|\[)"
    r"|^(?:import|export)\s+|^ {0,3}\[[^\]\n]+\]:[ \t]*(?:\n[ \t]*)?\S[^\n]*$"
    r"|^\s*\d+[.)][ \t]+|^\s*:::[\w-]*")

EXTRA_FENCE_SWITCHES = re.compile(
    r"\b(?:disableCopy|noCopy|switcher|lines|collapsed|expandable|hideCopy|oxfmt(?::(?:true|false))?)\b",
    re.I,
)

ESM_PROSE_RE = re.compile(
    r"(?:^|[\n\r]|[.;:]\s+)"
    r"(export\s+(?:default\s+)?(?:async\s+)?function\s+[\w$]+\s*\("
    r"|export\s+(?:const|let|var)\s+[\w${[\s,]+\s*="
    r"|import\s+(?:type\s+)?(?:\{[^}]+\}|\*\s+as\s+[\w$]+|[\w$]+)\s+from\s+['\"][^'\"]+['\"])"
)

VALID_ESM_LINE_RE = re.compile(
    r"^(?:import\s+(?:type\s+|defer\s+)?(?:\{|\*|['\"]|[\w$]+\s*(?:,|\s+from\b))"
    r"|export\s+(?:default\b|const\b|let\b|var\b|async\b|function\b|class\b|interface\b|type\b|\{|\*))"
)

COND_TAG_RE = re.compile(
    r"<(show|Show|\$Show|If|When)\b([^>]*)\b(?:when|if|condition)\s*=\s*(?:\{([^}]+)\}|\"([^\"]+)\"|'([^']+)')([^>]*)>",
    re.S,
)


@lru_cache(maxsize=1)
def _emoji_table():
    table = {}
    path = Path(__file__).resolve().parents[2] / "markdown" / "emoji_table.blood"
    if path.is_file():
        for name, shown in re.findall(r'Emoji\s*\{\s*name:\s*"([^"]+)",\s*shown:\s*"([^"]+)"\s*\}', path.read_text(encoding="utf-8")):
            table[name] = shown.replace("\ufe0f", "")
    return table


def words2(value):
    # Split CJK and Hangul characters individually so adjacent links/bold do not merge words.
    value = unicodedata.normalize("NFC", value).casefold()
    return re.findall(
        r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]|[^\W_\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+",
        value,
    )


def label2(value, kind="word"):
    text = unescape(value)
    emojis = _emoji_table()
    if kind == "word" and ":" in text and emojis:
        pos = 0
        for m in EMOJI_SHORTCODE_RE.finditer(text):
            shown = emojis.get(m.group(1))
            if shown is None:
                continue
            for w in words2(text[pos:m.start()]):
                yield kind, w
            yield "emoji", (shown, tuple(words2(m.group(1))))
            pos = m.end()
        for w in words2(text[pos:]):
            yield kind, w
        return
    for w in words2(text):
        yield kind, w


def captions2(info):
    """Keep literal titles and bare tab names. Ignore highlighting and copy switches."""
    lang, _, meta = info.strip().replace("\t", " ").partition(" ")
    if "=" in lang:
        lang, meta = "", info
    elif ":" in lang:
        lang, name = lang.split(":", 1)
        yield name
    if re.search(r"\blive(?:=true)?(?:\s|$)", meta):
        yield None
    # Explicit key=value captions first (including inside {{ filename: "..." }}).
    explicit = r"""(tabTitle|title|file[Nn]ame|file|caption)\s*[:=]\s*("[^"]*"|'[^']*'|[^\s,}]+)"""
    names = []
    for m in re.finditer(explicit, meta):
        name = m[2].strip("'\"")
        if not name.startswith("{"):
            names.insert(0 if m[1] == "tabTitle" else len(names), name)
    # Bracket captions [name] only when no explicit title/filename was given, outside {...} and quotes.
    if not names:
        stripped_braces = re.sub(r"""\{\{.*?\}\}|\{[^}]*\}|\S+=\[[^\]]*\]|"[^"]*"|'[^']*'""", " ", meta)
        for m in re.finditer(r"\[([^\]!][^\]]*)\]", stripped_braces):
            name = m[1].strip("'\"")
            if name and not name.startswith("{") and not re.fullmatch(r"[\d,\s-]+", name):
                names.append(name)
    if names:
        yield from (name for name in names if name.casefold() != lang.casefold())
        return
    if re.match(r"""(?:["'].*["']|/.*?/|(?:ins|del|mark)=|oxfmt:|config-tabs|hideClipboard)""", meta.lstrip()):
        return
    bare = re.sub(
        r"""\{\{.*?\}\}|\{[^}]*\}|\S+=("[^"]*"|'[^']*'|\S+)|\b(?:(?:npm|npx)2yarn|showLineNumbers|copy|wrap|twoslash|no-transpile|no-line-numbers|diff|editable|focus|no-copy|highlight|lineNumbers|live)\b""",
        "",
        meta,
    )
    bare = EXTRA_FENCE_SWITCHES.sub("", bare).strip()
    if bare and not bare.startswith("/") and bare.casefold() != lang.casefold() and re.match(r"""[\w./@"']""", bare):
        yield bare


def _safe_child(folder, root, rel):
    if "\x00" in rel or len(os.fsencode(rel)) > 1024:
        return None
    child = Path(os.path.normpath(folder / rel.lstrip("/")))
    if child.is_relative_to(root) and child.is_file() and child.resolve() == child and child.stat().st_size <= 131072:
        return child
    return None


def resolve2(page, root, name, kind):
    found = content.resolve(page, root, name, kind)
    if found is not None or not page or not root:
        return found
    ancestors = [p for p in page.parents if p.is_relative_to(root)]
    if kind == "import":
        if name.startswith("@site/docs/"):
            rel = name[len("@site/"):]
            for folder in ancestors:
                if child := _safe_child(folder, root, rel):
                    return child
        elif name.startswith("@/components/"):
            rel = "src/" + name[len("@/"):]
            for folder in ancestors:
                if child := _safe_child(folder, root, rel):
                    return child
    elif kind == "partial":
        rel = "_partials/" + name.lstrip("/")
        for folder in ancestors:
            for sub in ("", "content", "src"):
                base = folder / sub if sub else folder
                if child := _safe_child(base, root, rel):
                    return child
    return None


def include2(page, root, name, kind, depth, budget):
    if page and root and depth < 4 and budget[0] > 0:
        budget[0] -= 1
        child = resolve2(page, root, name, kind)
        if child and child.stat().st_size <= budget[1]:
            budget[1] -= child.stat().st_size
            yield from read_source2(child.read_text(errors="replace"), child, root, depth + 1, budget)
            return
    yield "import", name


def read_source2(s, page=None, root=None, depth=0, budget=None):
    """Yield one ordered expected stream. Reuses content.py rules with repaired tokenization."""
    if budget is None:
        budget = [24, 524288]
    s = s.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    front = re.match(r"---[ \t]*\n(.*?)^---[ \t]*$", s, re.M | re.S)
    pos = 0
    if front:
        yield from label2(front[1], "metadata")
        pos = front.end()
    imports = {}
    while m := TOKEN2.search(s, pos):
        yield from label2(s[pos:m.start()])
        token = m[0]
        pos = m.end()
        if f := FENCE.fullmatch(token):
            end = re.compile(r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*" + f[2][0] + "{%d,}[ \t]*$" % len(f[2])).search(s, pos)
            for name in captions2(f[3]):
                if name is None:
                    yield "live", "example"
                else:
                    yield from label2(name, "caption")
            for line in s[pos:end.start() if end else len(s)].splitlines():
                if ">" in f[1]:
                    line = re.sub(r"^(?:[ \t]*>[ \t]?)+", "", line, count=1)
                cleaned = ANSI_RE.sub("", line).strip()
                if cleaned:
                    yield "code", cleaned
            pos = end.end() if end else len(s)
        elif token.startswith("`"):
            end = s.find(token, pos)
            if end >= 0 and "\n\n" not in s[pos:end]:
                yield from (("inline", w) for w in words2(s[pos:end]))
                pos = end + len(token)
        elif token in ("<!--", "{/*"):
            close = "-->" if token == "<!--" else "*/}"
            end = s.find(close, pos)
            if end >= 0:
                pos = end + len(close)
        elif token.startswith(("import", "export")):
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
            yield from include2(page, root, token[8:].strip()[1:-1], "include", depth, budget)
        elif token.startswith("<http"):
            yield from label2(token[1:-1], "link")
        elif token.startswith("<"):
            pos = balanced(s, pos, ">")
            tag = s[m.start():pos]
            name = token[1:]
            # Skip non-visible metadata/script/style blocks, matching Blood's silent rule.
            if name in ("head", "script", "style") and not tag.endswith("/>"):
                close_m = re.search(rf"</{name}\s*>", s[pos:], re.I)
                if close_m:
                    pos += close_m.end()
                continue
            props = {a[1]: next(v for v in a.groups()[1:] if v is not None) for a in PROP.finditer(tag)}
            if name in ("img", "Image") or (name == "Frame" and "src" in props):
                yield "picture", " ".join(words2(unescape(props.get("alt", ""))))
            if name in ("iframe", "video", "Video", "Stackblitz", "Playground", "Demo", "Gated", "ComponentPreview",
                        "ExampleTabs", "SnackInline", "LivePreview", "CodeSandbox", "RulePlaygroundLink"):
                yield "live", name
            if name in ("APIInstallSection", "InstallPackages", "APISection"):
                yield "generated", name
            if name in imports:
                yield from include2(page, root, imports[name], "import", depth, budget)
            if name in ("Include", "CodeSnippet", "CodeSnippets", "Snippet"):
                path = next((props[k] for k in ("path", "src", "file", "name") if k in props), "")
                if path.endswith((".md", ".mdx")) or (name == "Include" and path):
                    yield from include2(page, root, path, "include" if name == "Include" else "snippet", depth, budget)
            if name in ("$Partial", "Partial") and "path" in props and props["path"].endswith((".md", ".mdx")):
                yield from include2(page, root, props["path"], "partial", depth, budget)
            fields = VISIBLE.copy()
            if name in ("ParamField", "ResponseField", "Property", "APIMethod"):
                fields.update(("name", "body", "path", "query", "header", "type", "default", "defaultValue"))
            if name == "Icon":
                fields.update(("name", "icon"))
            if name.endswith(("File", "Folder")):
                fields.add("name")
            for key, value in props.items():
                if key in fields:
                    yield from label2(value, "property")
            if name in ("Code", "CodeBlock", "Snippet") and "code" in props:
                for line in props["code"].splitlines():
                    cleaned = ANSI_RE.sub("", line).strip()
                    if cleaned:
                        yield "code", cleaned
        elif token == "{":
            stop = balanced(s, pos, "}")
            body = s[pos:stop - 1].strip()
            if stop > pos and len(body) >= 2 and body[0] in "'\"`" and body[-1] == body[0]:
                yield from label2(body[1:-1])
            pos = stop
        elif token.endswith(("](", "][")):
            text = token[token.index("[") + 1:-2]
            if token.startswith("!"):
                yield "picture", " ".join(words2(unescape(text)))
            elif "![" in text:
                yield from read_source2(text)
            else:
                cleaned = INLINE_TAG_RE.sub(" ", text)
                yield from label2(cleaned, "link")
            pos = balanced(s, pos, PAIRS[token[-1]])
    yield from label2(s[pos:])


def article_events2(element, inline=False):
    if element.tag == "pre":
        for line in element.text_content().splitlines():
            cleaned = ANSI_RE.sub("", line).strip()
            if cleaned:
                yield "code", cleaned
        return
    if element.tag == "img":
        if DATA_IMAGE_RE.match(element.get("src", "")):
            yield "picture", " ".join(words2(element.get("alt", "")))
        return
    inline = inline or element.tag == "code"
    if element.text:
        yield ("inline" if inline else "text"), element.text
    for child in element:
        if child.tag != "details" or "open" in child.attrib:
            yield from article_events2(child, inline)
        if child.tail:
            yield ("inline" if inline else "text"), child.tail


def _strip_fences_and_comments(source):
    out = []
    pos = 0
    s = source.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    front = re.match(r"---[ \t]*\n(.*?)^---[ \t]*$", s, re.M | re.S)
    front_text = front[1] if front else ""
    if front:
        pos = front.end()
    pat = re.compile(r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*(?:`{3,}|~{3,})[^\n]*\n|<!--|\{/\*")
    while m := pat.search(s, pos):
        out.append(s[pos:m.start()])
        tok = m[0]
        pos = m.end()
        if f := FENCE.fullmatch(tok):
            end = re.compile(r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*" + f[2][0] + "{%d,}[ \t]*$" % len(f[2])).search(s, pos)
            pos = end.end() if end else len(s)
        else:
            close = "-->" if tok == "<!--" else "*/}"
            end = s.find(close, pos)
            pos = end + len(close) if end >= 0 else len(s)
    out.append(s[pos:])
    return front_text, "".join(out)


def _body_visible_nodes(body, has_frontmatter):
    """Return non-<pre>, non-<code>, non-closed-<details> text chunks, excluding Blood's frontmatter table."""
    first_child = body[0] if len(body) else None
    skip_front = first_child if (has_frontmatter and first_child is not None and first_child.tag == "table") else None
    chunks = []

    def walk(el):
        if el is skip_front or el.tag in ("pre", "code", "math", "svg"):
            return
        if el.tag == "details" and "open" not in el.attrib:
            return
        if el.text:
            chunks.append(el.text)
        for child in el:
            walk(child)
            if child.tail:
                chunks.append(child.tail)

    walk(body)
    return chunks


def _extract_condition_values(expr):
    vals = []
    # Match === 'next', == "astro", !== 'foo', .includes('bar')
    for m in re.finditer(r"""(?:===?|!==?|\.includes\()\s*['"]([^'"]+)['"]""", expr):
        vals.append(m.group(1))
    if not vals:
        # Match key:value (e.g. sdk:dart) or plain string
        if ":" in expr and not re.search(r"[\s()=]", expr):
            vals.append(expr.split(":", 1)[1])
        else:
            cleaned = expr.strip().strip("'\"")
            if cleaned:
                vals.append(cleaned)
    return vals


def _outer_cond_branches(source):
    """Find conditional branches outside outer code fences/comments, keeping fences inside branches."""
    s = source.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    front = re.match(r"---[ \t]*\n(.*?)^---[ \t]*$", s, re.M | re.S)
    pos = front.end() if front else 0
    outer_pat = re.compile(
        r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*(?:`{3,}|~{3,})[^\n]*\n|<!--|\{/\*"
        r"|<(?P<tag>show|Show|\$Show|If|When)\b(?P<a1>[^>]*)\b(?:when|if|condition)\s*=\s*"
        r"(?:\{(?P<e1>[^}]+)\}|\"(?P<e2>[^\"]+)\"|'(?P<e3>[^']+)')(?P<a2>[^>]*)>",
        re.S,
    )
    branches = []
    while m := outer_pat.search(s, pos):
        tok = m[0]
        if f := FENCE.fullmatch(tok):
            end = re.compile(r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*" + f[2][0] + "{%d,}[ \t]*$" % len(f[2])).search(s, m.end())
            pos = end.end() if end else len(s)
            continue
        if tok in ("<!--", "{/*"):
            close = "-->" if tok == "<!--" else "*/}"
            end = s.find(close, m.end())
            pos = end + len(close) if end >= 0 else len(s)
            continue
        tag_name = m.group("tag")
        expr = next(v for v in (m.group("e1"), m.group("e2"), m.group("e3")) if v is not None)
        if tok.endswith("/>"):
            pos = m.end()
            continue
        depth = 1
        scan = m.end()
        inner_pat = re.compile(
            r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*(?:`{3,}|~{3,})[^\n]*\n"
            rf"|<(?P<close>/?){re.escape(tag_name)}\b[^>]*>"
        )
        close_start = -1
        while tm := inner_pat.search(s, scan):
            if tf := FENCE.fullmatch(tm[0]):
                fend = re.compile(r"(?m)^(?:[ \t]*>[ \t]?)*[ \t]*" + tf[2][0] + "{%d,}[ \t]*$" % len(tf[2])).search(s, tm.end())
                scan = fend.end() if fend else len(s)
                continue
            if tm.group("close") == "/":
                depth -= 1
                if depth == 0:
                    close_start = tm.start()
                    pos = tm.end()
                    break
            elif not tm[0].endswith("/>"):
                depth += 1
            scan = tm.end()
        if close_start < 0:
            pos = m.end()
            continue
        inner = s[m.end():close_start]
        vals = _extract_condition_values(expr)
        all_items = [
            (k, v) for k, v in read_source2(inner)
            if k in ("word", "inline", "link", "code", "property") and v
        ]
        # Prefer first non-property body items so a leading <TabPanel label=...> stays in the label window.
        body_items = [(k, v) for k, v in all_items if k != "property"]
        anchor_items = body_items[:4] if body_items else all_items[:4]
        first_code = next(((k, v) for k, v in body_items if k == "code"), None)
        # Check if the branch immediately opens with a TabPanel/Tab whose id/value matches the condition.
        tab_match = re.match(r"\s*<(?:TabPanel|Tab|Tabs\.Tab)\b([^>]*)>", inner)
        tab_id = ""
        tab_label_words = []
        if tab_match:
            tprops = {a[1]: next(v for v in a.groups()[1:] if v is not None) for a in PROP.finditer(tab_match.group(1))}
            tab_id = (tprops.get("id") or tprops.get("value") or "").strip().casefold()
            tab_label = (tprops.get("label") or tprops.get("title") or "").strip()
            tab_label_words = words2(tab_label)
        if vals and anchor_items:
            prev_text = INLINE_TAG_RE.sub(" ", s[max(0, m.start() - 200):m.start()])
            prev_words = words2(prev_text)[-3:]
            branches.append((tag_name, expr.strip(), vals, prev_words, anchor_items, first_code, tab_id, tab_label_words))
    return branches


def _stream_has_word(item, word):
    kind, val = item
    if kind == "text":
        return val == word
    return word in words2(val)


def _advance_past_prev(stream, cursor, prev_words):
    """Advance cursor past preceding words (prose or code) if they appear in order."""
    if not prev_words:
        return cursor
    for i in range(cursor, len(stream)):
        if not _stream_has_word(stream[i], prev_words[0]):
            continue
        pos = i
        ok = True
        for pw in prev_words[1:]:
            found = -1
            for j in range(pos, min(len(stream), pos + 8)):
                if _stream_has_word(stream[j], pw):
                    found = j
                    break
            if found < 0:
                ok = False
                break
            pos = found
        if ok:
            return pos + 1
    return cursor


def _check_conditions(source, article_events_list):
    """Flag conditional branches (<show when={...}> etc.) rendered without visible branch labels."""
    branches = _outer_cond_branches(source)
    if len(branches) < 2:
        return None

    # Build linear event stream of (kind, value) for the rendered article
    stream = []
    for k, v in article_events_list:
        if k == "code":
            stream.append(("code", v))
        elif k != "picture":
            for w in words2(v):
                stream.append(("text", w))

    # Locate each branch in order and check whether visible text right at the branch names its condition values
    cursor = 0
    for tag_name, expr, vals, prev_words, anchor_items, first_code, tab_id, tab_label_words in branches:
        search_from = _advance_past_prev(stream, cursor, prev_words)
        first_kind, first_val = anchor_items[0]
        match_key = "code" if first_kind == "code" else "text"
        branch_start = -1
        if first_code is not None and match_key != "code":
            code_pos = next((k for k in range(search_from, len(stream)) if stream[k] == first_code), -1)
            if code_pos >= 0:
                for i in range(code_pos - 1, max(search_from - 1, code_pos - 80), -1):
                    if stream[i] == (match_key, first_val):
                        if len(anchor_items) >= 2:
                            sk = "code" if anchor_items[1][0] == "code" else "text"
                            sv = anchor_items[1][1]
                            if not any(stream[j] == (sk, sv) for j in range(i + 1, min(code_pos, i + 20))):
                                continue
                        branch_start = i
                        break
        if branch_start < 0:
            for i in range(search_from, len(stream)):
                if stream[i] == (match_key, first_val):
                    if len(anchor_items) >= 2:
                        sk = "code" if anchor_items[1][0] == "code" else "text"
                        sv = anchor_items[1][1]
                        if not any(stream[j] == (sk, sv) for j in range(i + 1, min(len(stream), i + 20))):
                            continue
                    branch_start = i
                    break
        if branch_start < 0:
            continue
        # Bound the visible label window right before this branch: after search_from, max 25 tokens
        win_start = max(search_from, branch_start - 25)
        if prev_words:
            pw = prev_words[-1]
            for j in range(branch_start - 1, win_start - 1, -1):
                if _stream_has_word(stream[j], pw):
                    win_start = j + 1
                    break
        label_tokens = [v for k, v in stream[win_start:branch_start] if k == "text"]
        label_blob = " ".join(label_tokens)
        missing_vals = []
        for val in vals:
            vwords = words2(val)
            direct_ok = bool(vwords) and all(w in label_tokens or w in label_blob for w in vwords)
            tab_ok = (
                bool(tab_id)
                and tab_id == val.strip().casefold()
                and bool(tab_label_words)
                and all(w in label_tokens for w in tab_label_words)
            )
            if not (direct_ok or tab_ok):
                missing_vals.append(val)
        if missing_vals:
            return f"<{tag_name} when={expr[:50]}>"
        cursor = branch_start + 1
    return None


def _check_prose_as_esm(body):
    """Flag prose wrongly swallowed into Blood's 'Imports and exports' folded block."""
    for det in body.xpath(".//details"):
        prev = det.getprevious()
        if prev is None or "Imports and exports" not in prev.text_content():
            continue
        for code_el in det.xpath("./code"):
            text = code_el.text_content().strip()
            if not text:
                continue
            first_line = text.splitlines()[0].strip()
            if first_line.startswith(("import ", "export ")) and not VALID_ESM_LINE_RE.match(first_line):
                return first_line[:80]
    return None


def _check_code_as_prose(body_src, body):
    """Flag JS/TS import or export program code leaked into visible article prose."""
    # Strip inline backtick spans so prose quoting code does not look like a top-level ESM declaration.
    src_no_inline = re.sub(r"`[^`\n]+`", "", body_src)
    decls = []
    for m in re.finditer(
        r"(?m)^[ \t]*(export\s+(?:default\s+)?(?:async\s+)?function\s+[\w$]+\s*\("
        r"|export\s+(?:const|let|var)\s+[\w${[\s,]+\s*="
        r"|import\s+(?:type\s+)?(?:\{[^}]+\}|\*\s+as\s+[\w$]+|[\w$]+)\s+from\s+['\"][^'\"]+['\"])",
        src_no_inline,
    ):
        decls.append(m.group(1).strip())
    if not decls:
        return None
    for el in body.xpath(".//p | .//li | .//blockquote"):
        if any(
            a.tag in ("pre", "svg", "math") or (a.tag == "details" and "open" not in a.attrib)
            for a in el.iterancestors()
        ):
            continue
        txt = el.text_content()
        for decl in decls:
            needle = decl[:24] if len(decl) > 24 else decl
            if needle in txt:
                return decl[:80]
    return None


def _balanced_brace_spans(text):
    """Return top-level balanced {...} substrings and whether any unmatched brace remains."""
    spans = []
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            if depth == 0:
                return spans, True
            depth -= 1
            if depth == 0:
                spans.append(text[start:i + 1])
    return spans, depth != 0


def _literal_brace_allowed(body_src, chunk):
    """Return True only when every brace in chunk is backed by escaped or quoted literal text in source."""
    spans, unmatched = _balanced_brace_spans(chunk)
    if unmatched:
        if r"\{" not in body_src and r"\}" not in body_src:
            return False
    for seg in spans:
        escaped = seg.replace("{", r"\{").replace("}", r"\}")
        if escaped in body_src:
            continue
        if (
            f'"{seg}"' in body_src
            or f"'{seg}'" in body_src
            or f"`{seg}`" in body_src
            or re.search(r"""["'`][^"'`\n]*""" + re.escape(seg) + r"""[^"'`\n]*["'`]""", body_src)
        ):
            continue
        if re.search(r"=\s*" + re.escape(seg), body_src):
            return False
        if seg not in body_src:
            return False
        if re.search(r"(?m)^\s*" + re.escape(seg) + r"\s*$", body_src):
            return False
        if not (re.search(r"\$" + re.escape(seg), body_src) or ":" in seg or "{" in seg[1:]):
            return False
    return True


def check(source, article, page=None, root=None):
    """Score one exported HTML article. Returns {'missing': {...}, 'wrong': {...}}."""
    expected = list(read_source2(source, page, root))
    tree = html.fromstring(article, parser=html.HTMLParser(encoding="utf-8", huge_tree=True, no_network=True))
    [body] = tree.xpath("descendant-or-self::article")

    events = list(article_events2(body))
    locations = defaultdict(list)
    emojis = _emoji_table()
    emoji_chars = set(emojis.values())
    index = 0
    for kind, value in events:
        if kind in ("code", "picture"):
            locations[kind, value].append(index)
            if kind == "picture" and value:
                locations[kind, ""].append(index)
            index += 1
        else:
            norm = value.replace("\ufe0f", "")
            # Index emoji characters and words in reading order with distinct positions.
            pos_v = 0
            for ch_i, ch in enumerate(norm):
                if ch in emoji_chars:
                    for word in words2(norm[pos_v:ch_i]):
                        locations["text", word].append(index)
                        index += 1
                    locations["emoji", ch].append(index)
                    for word in words2(ch):
                        locations["text", word].append(index)
                    index += 1
                    pos_v = ch_i + 1
            for word in words2(norm[pos_v:]):
                locations["text", word].append(index)
                index += 1

    missing = {}
    pos = 0
    for kind, value in expected:
        if kind in ("live", "import", "generated"):
            missing.setdefault(kind, value)
            continue
        if kind == "emoji":
            shown, name_words = value
            hits = locations["emoji", shown]
            at = bisect_left(hits, pos)
            if at < len(hits):
                pos = hits[at] + 1
                continue
            # Also allow the literal shortcode words in order if Blood did not convert it
            cur = pos
            ok = True
            for w in name_words:
                wh = locations["text", w]
                wat = bisect_left(wh, cur)
                if wat == len(wh):
                    ok = False
                    break
                cur = wh[wat] + 1
            if ok:
                pos = cur
            else:
                missing.setdefault("word", "_".join(name_words))
            continue
        key = kind if kind in ("code", "picture") else "text"
        hits = locations[key, value]
        at = bisect_left(hits, pos)
        if at == len(hits):
            missing.setdefault(kind, value[:80])
        else:
            pos = hits[at] + 1

    front_text, body_src = _strip_fences_and_comments(source)
    body_chunks = _body_visible_nodes(body, bool(front_text))
    body_text = " ".join(body_chunks)

    # Shown wrongly (separate class from missing)
    wrong = {}
    if diag := re.search(r"\bLine \d+:", body_text):
        if diag[0] not in source:
            wrong["diagnostic"] = diag[0]
    if prose_esm := _check_prose_as_esm(body):
        wrong["prose_as_esm"] = prose_esm
    if code_prose := _check_code_as_prose(body_src, body):
        wrong["code_as_prose"] = code_prose
    if cond := _check_conditions(source, events):
        wrong["condition"] = cond

    # Unavailable / Missing labels in visible body text
    if unavail := re.search(r"\bunavailable\b|\bMissing (?:[./@]|\S+\.\w+)", body_text):
        if body_text.count(unavail[0]) > source.count(unavail[0]):
            missing["unavailable"] = unavail[0]

    # Strict raw tag check (ignore only tags verbatim in frontmatter, escaped, or inside quoted literals in source)
    for m in RAW_TAG_RE.finditer(body_text):
        tag = m.group(0)
        esc1 = "\\" + tag
        esc2 = "\\" + tag[:-1] + "\\>"
        esc3 = "&lt;" + tag[1:-1] + "&gt;"
        quoted = bool(re.search(r"""(?:"[^"\n]*""" + re.escape(tag) + r"""[^"\n]*"|'[^'\n]*""" + re.escape(tag) + r"""[^'\n]*')""", body_src))
        if tag in front_text or esc1 in body_src or esc2 in body_src or esc3 in body_src or quoted:
            continue
        missing.setdefault("raw tag", tag)
        break

    # Strict braces check (ignore only frontmatter table & literal escaped/quoted braces)
    if "code_as_prose" not in wrong:
        for chunk in body_chunks:
            if "{" not in chunk and "}" not in chunk:
                continue
            if not _literal_brace_allowed(body_src, chunk):
                missing.setdefault("braces", "{" if "{" in chunk else "}")
                break

    return {"missing": missing, "wrong": wrong}


def inspect(source, article, page=None, root=None):
    """Flat dict compatibility wrapper. Empty dict means complete and not shown wrongly."""
    res = check(source, article, page, root)
    out = dict(res["missing"])
    if res["wrong"]:
        out["shown wrongly"] = next(iter(res["wrong"]))
    return out
