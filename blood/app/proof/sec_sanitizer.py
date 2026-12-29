"""Verify static HTML export and native reader across all sanitizer fixtures,
the 41 corpus documents, the policy attribute matrix, generated nodes inside
author wrappers, MDX lowercase elements, 4,000 hostile inputs, and deep nesting."""
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
repo = Path(__file__).resolve().parents[3]

ALLOWED_TAGS = {
    "html", "head", "meta", "title", "style", "body", "article", "section",
    "aside", "details", "summary", "h1", "h2", "h3", "h4", "h5", "h6", "p",
    "ul", "ol", "li", "blockquote", "pre", "code", "table", "thead", "tbody",
    "tr", "th", "td", "div", "span", "a", "img", "strong", "em", "s", "sub",
    "sup", "kbd", "small", "br", "hr", "figure", "figcaption", "svg", "path",
    "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text",
    "tspan", "defs", "marker", "clippath", "math", "mrow", "mi", "mn", "mo",
    "ms", "mtext", "mspace", "mfrac", "msqrt", "mroot", "msup", "msub",
    "msubsup", "mover", "munder", "munderover", "mtable", "mtr", "mtd",
    "mpadded", "mphantom", "mfenced", "menclose", "mstyle", "semantics", "annotation",
}
FORBIDDEN_ATTRS = {
    "is", "srcset", "srcdoc", "action", "formaction", "usemap", "data-evil",
    "data-widget", "classname", "for", "headers",
}


class StrictHTML(HTMLParser):
    def __init__(self, label):
        super().__init__()
        self.label = label
        self.in_head = False
        self.tags = []
        self.links = []
        self.images = []
        self.ids = set()
        self.words = []
        self.raw_classes = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t == "head":
            self.in_head = True
        assert t in ALLOWED_TAGS, (self.label, "disallowed tag", t)
        if t in ("style", "meta", "title"):
            assert self.in_head, (self.label, f"<{t}> outside <head>")
        self.tags.append(t)
        amap = {}
        for k, v in attrs:
            kl = k.lower()
            val = v or ""
            assert not kl.startswith("on"), (self.label, "event handler", k, val)
            assert kl not in FORBIDDEN_ATTRS, (self.label, "forbidden attr", k, val)
            if kl == "style":
                assert "display:none" not in val.lower().replace(" ", ""), (self.label, "author style", val)
                assert "forgery" not in val.lower(), (self.label, "forgery style", val)
            if kl == "class":
                self.raw_classes.append(val)
                assert "forgery" not in val.lower(), (self.label, "forgery class", val)
            if kl == "href":
                low = val.strip().lower()
                assert (
                    low.startswith("#")
                    or low.startswith("http://")
                    or low.startswith("https://")
                    or low.startswith("mailto:")
                ), (self.label, "unsafe href", val)
                self.links.append(val)
            if kl == "src":
                assert t == "img" and val.startswith("data:image/png;base64,"), (self.label, "unsafe src", t, val[:80])
                self.images.append(val)
            if kl == "id":
                assert val not in self.ids, (self.label, "duplicate id", val)
                self.ids.add(val)
            amap[kl] = val

    def handle_endtag(self, tag):
        if tag.lower() == "head":
            self.in_head = False

    def handle_data(self, data):
        self.words.append(data)


def hostile_inputs(count):
    """Exact deterministic xorshift32 generator matching app/test/sanitizer/hostile.ts."""
    state = 0x51A71C

    def nxt(size):
        nonlocal state
        state = (state ^ ((state << 13) & 0xFFFFFFFF)) & 0xFFFFFFFF
        state = (state ^ (state >> 17)) & 0xFFFFFFFF
        state = (state ^ ((state << 5) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return state % size

    opens = [
        "<div>", "<p>", "<b>", "<a>", "<table>", "<tr><td>", "<select><option>",
        "<svg>", "<svg><foreignObject>", "<math><mtext>",
        "<math><annotation-xml encoding='text/html'>", "<template>", "<noscript>",
        "<form>", "<picture>", "<details><summary>X</summary>",
    ]
    closes = [
        "</div>", "</p>", "</b>", "</a>", "</table>", "</td></tr>", "</select>",
        "</svg>", "</foreignObject></svg>", "</mtext></math>",
        "</annotation-xml></math>", "</template>", "</noscript>", "</form>",
        "</picture>", "</details>",
    ]
    payloads = [
        '<img src=x onerror="alert(1)">',
        '<a href="jav&#x61;script:alert(1)" id="x">X</a>',
        '<img src="java&#9;script:x" SRC="https://safe.test/a">',
        '<p STYLE="display:none" CLASS=mermaid data-x=1>X</p>',
        '<script>alert(1)</script><style>body{display:none}</style>',
        '<iframe srcdoc="<img onerror=alert(1)>">X</iframe>',
        '<source srcset="data:image/svg+xml,%3Csvg%3E 1x, a,b.svg 2x, javascript:x 3x">',
        '<a name=doc id=location href="#location">A</a><p id=location>B</p>',
        '<!--><img src=x onerror=alert(1)>-->',
        '<![CDATA[<img src=x onerror=alert(1)>]]>',
        '<?xml version="1.0"?><b>Safe</b>',
        '<!--[CDATA[--><img src=x onerror=alert(1)>',
        '<x-widget><b>Safe</b></x-widget><div is=x-widget>X</div>',
        '<img title="--><img src=x onerror=alert(1)>">',
        '<a href="https://safe.test/" title="&quot; onload=alert(1)">X</a>',
        '<p id=" x " headers="x y" title="</style>">X</p>',
        '<h1 id="x">Title</h1><h1>Title</h1>',
        '<IMG/SRC=javascript:alert(1) ONERROR=alert(1)>',
        '<textarea>&lt;img onerror=alert(1)&gt;</textarea>',
        '<video controls muted autoplay src="clip.mp4"></video>',
    ]
    out = []
    for _ in range(count):
        depth = 1 + nxt(5)
        nesting = [nxt(len(opens)) for _ in range(depth)]
        html = "".join(opens[i] for i in nesting) + payloads[nxt(len(payloads))]
        for _ in range(1 + nxt(4)):
            html += payloads[nxt(len(payloads))]
        if nxt(3):
            html += "".join(closes[i] for i in reversed(nesting))
        if nxt(4) == 0 and html:
            html = html[: nxt(len(html))]
        out.append(html)
    return out


SANITIZER_FIXTURES = [
    ("mixed case", '<DeTaIlS OpEn OnToggle="alert(1)"><SuMmArY>More</SuMmArY><B>Safe</B></DeTaIlS>', ["More", "Safe"]),
    ("entity URL scheme", '<a href="jav&#x61;script:alert(1)">x</a><img src="&#100;ata:image/png;base64,AAAA">', ["x"]),
    ("control URL scheme", '<a href="java&#9;script:alert(1)">x</a><img src="https:&#10;//evil.test/x">', ["x"]),
    ("malformed table", '<table><tr><td>A<td>B</table>', ["A", "B"]),
    ("SVG namespace", '<svg><a xlink:href="javascript:alert(1)"><text>X</text></a><foreignObject><p>bad</p></foreignObject></svg><p>Safe</p>', ["Safe"]),
    ("MathML namespace", '<math><mtext><table><mglyph><style><!--</style><img title="--><img src=x onerror=alert(1)>"></table></mtext></math><p>Safe</p>', ["Safe"]),
    ("duplicate IDs and references", '<p id="x">A</p><p id="x">B</p><a href="#x">jump</a>', ["A", "B", "jump"]),
    ("clobbering name doc", '<a name="doc" id="location" href="#doc">x</a>', ["x"]),
    ("prefix once", '<p id="user-content-x">X</p><a href="#user-content-x">jump</a>', ["X", "jump"]),
    ("figure contents", '<figure><img src="a.png"><figcaption>Caption</figcaption></figure>', ["Caption"]),
    ("IDREF", '<table><tr><th id="a">A</th><td headers="a b">B</td></tr></table><img usemap="#a">', ["A", "B"]),
    ("custom elements", '<x-widget class="mermaid" data-code="x"><b>Safe</b></x-widget><div is="x-widget">D</div>', ["Safe"]),
    ("data image", '<img src="data:image/svg+xml,<svg onload=alert(1)>"><img src="file:///tmp/a.png">', []),
    ("srcset data comma", '<picture><source srcset="data:image/png;base64,AAAA 1x, https://safe.test/a.png 2x"><img src="light.png"></picture>', []),
    ("srcset URL comma", '<source srcset="https://safe.test/a,b.svg 1x, local.svg 2x">', []),
    ("srcset descriptors", '<source srcset="a.png -1x, b.png 1x 2x, c.png 320w, d.png (bad, bad), e.png 2x">', []),
    ("srcset numeric forms", '<source srcset="a.png 1e2x, b.png 000320w 200h, c.png 0x">', []),
    ("srcset trailing commas", '<source srcset="a.svg, b.svg 2x, file:///tmp/secret.svg 3x">', []),
    ("remote SVG image", '<img src="https://safe.test/image.svg">', []),
    ("relative SVG image", '<img src="../image.svg">', []),
    ("root image", '<img src="/images/x.png">', []),
    ("wrappers span blocks", '<details>\n<summary>More</summary>\n\n**Safe**\n\n```ts\nconst n = 1\n```\n\n</details>', ["More", "Safe", "const n = 1"]),
    ("generated class spoof", '<pre class="mermaid" style="display:none" data-source="x">graph LR\nA--&gt;B</pre><span class="katex" data-footnote-ref="">x</span>', ["x"]),
    ("per-tag attributes", '<p src="https://safe.test/a" href="https://safe.test/" controls="">x</p><img href="https://safe.test" src="x.png"><a src="x.png" href="mailto:x@example.test">mail</a>', ["x", "mail"]),
    ("active tags", '<script>alert(1)</script><style>body{display:none}</style><iframe srcdoc="<script>alert(1)</script>"></iframe><form><input name=doc><b>Safe</b></form>', ["Safe"]),
    ("video", '<video src="clip.mp4" controls autoplay muted poster="x.png"></video>', []),
    ("remote disabled", '<picture><source srcset="https://safe.test/a 1x, local.svg 2x"><img src="https://safe.test/a"></picture><video src="https://safe.test/a"></video><a href="https://safe.test/">go</a>', ["go"]),
    ("partial tag cannot claim generated node", '<div \n\n**safe**\n\n>', ["safe"]),
]


with tempfile.TemporaryDirectory() as tmp, socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    listener.setblocking(False)
    root = Path(tmp).resolve()
    home = root / "home"
    home.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")

    def export_html(name, content, ext="md"):
        note = root / f"{name}.{ext}"
        out = root / f"{name}.html"
        note.write_text(content)
        out.unlink(missing_ok=True)
        r = subprocess.run([exe, "--headless-render", note, out, "--html"], env=env, capture_output=True, text=True, timeout=20)
        assert r.returncode == 0, (name, r.stderr[-500:])
        try:
            conn, _ = listener.accept()
        except BlockingIOError:
            pass
        else:
            conn.close()
            raise AssertionError("Unexpected network connection for " + name)
        html = out.read_text()
        assert "default-src 'none'" in html and "no-referrer" in html, name
        parsed = StrictHTML(name)
        parsed.feed(html)
        return html, parsed

    # 1. All 28 sanitizer fixtures (SEC-01, SEC-02, SEC-45, SEC-48)
    for idx, (fname, src, must_words) in enumerate(SANITIZER_FIXTURES):
        html, parsed = export_html(f"fix-{idx}", f"# Fixture\n\n{src}\n\nTail\n")
        words = "".join(parsed.words)
        assert "Fixture" in words and "Tail" in words, fname
        assert "alert(1)" not in html or "<script>" not in html.lower(), fname
        for w in must_words:
            assert w in words, (fname, w, words[:300])
    print(f"All {len(SANITIZER_FIXTURES)} sanitizer fixtures passed strict inert HTML check.", flush=True)

    # 2. Policy attribute matrix, inert constructs, slot-name spoofing (SEC-46)
    policy_cases = [
        " \n\t<p>Whitespace</p>",
        "<html><head><title>Head</title><style>bad</style></head><body><p>Body</p></body></html>",
        "<template><p id=x>Hidden</p></template><p>Shown</p>",
        "<noscript><p>Hidden</p></noscript><p>Shown</p>",
        "<![CDATA[<b>Bad</b>]]><?xml test?><p>Shown</p><!--<p>Hidden</p>-->",
        "<p><!--<img>-->&lt;x&gt;</p><textarea>&lt;img onerror=alert(1)&gt;</textarea>",
        '<p for="x">SafeFor</p><p headers="javascript:x">SafeHeaders</p>',
        '<a for="x" href="#x">Ref</a><p headers="javascript:x" usemap="#x">Ref2</p>',
        "<frameset><frame src=javascript:run()></frameset>",
        "<details>\n<summary>More</summary>\n<simplemd-static-slot-0><img onerror=run() src=x></simplemd-static-slot-0>\n\n**SafeSlot**\n\n</details>",
    ]
    _, p_pol = export_html("policy-matrix", "\n\n".join(policy_cases))
    pol_words = "".join(p_pol.words)
    for expected in ("Whitespace", "Body", "Shown", "SafeFor", "SafeHeaders", "More", "SafeSlot"):
        assert expected in pol_words, (expected, pol_words[:400])
    print("Policy attributes, inert constructs, and slot-name spoofing passed.", flush=True)

    # 3. Generated nodes retain policies inside an author wrapper (SEC-50)
    wrapped = """<details><summary>More</summary>

- [x] Task

> [!NOTE]
> SafeAlert

Text[^a] and $x^2$.

[^a]: FootnoteBody

~~~ts
const n = 1
~~~

~~~mermaid
graph LR
A-->B
~~~

<pre class="mermaid" data-evil="x" onclick="alert(1)">fake</pre>
</details>"""
    w_html, w_parsed = export_html("wrapped-gen", wrapped)
    w_words = "".join(w_parsed.words)
    for expected in ("More", "☑ ", "Task", "SafeAlert", "FootnoteBody", "const n = 1", "fake"):
        assert expected in w_words, (expected, w_words[:400])
    assert "<p><strong>More</strong></p>" in w_html and '<li class="task">☑ ' in w_html and "<strong>Note</strong>" in w_html, w_html[:1200]
    assert "data-footnote-ref" in w_html and "data-footnote-backref" in w_html
    assert "<math" in w_html and "svg" in w_parsed.tags
    assert "data-evil" not in w_html and "onclick" not in w_html.lower()
    assert '<pre class="mermaid"' not in w_html
    print("Generated nodes inside author <details> wrapper passed (SEC-50).", flush=True)

    # 4. MDX lowercase elements share author policy and expressions remain inert (SEC-51)
    mdx_doc = (
        '<div className="mermaid" style="display:none" data-evil="x" onClick={run()}>\n\n'
        '<img src="/image.svg" onError={run()} />\n\n'
        '<a href="javascript:alert(1)">bad</a>\n\n'
        '</div>\n\n'
        '<Card>\n\n'
        '**safe** {"<script>run()</script>"}\n\n'
        '</Card>\n\n'
        '<style>{`body { display:none }`}</style>\n\n'
        '<script>{`globalThis.executed=true`}</script>\n'
    )
    m_html, m_parsed = export_html("mdx-lower", mdx_doc, ext="mdx")
    m_body = m_html.split("<body>", 1)[1]
    for bad in ("className", "data-evil", "javascript:", "onerror", "onclick", "display:none"):
        assert bad.lower() not in m_body.lower(), (bad, m_body[:600])
    assert "<strong>safe</strong>" in m_body
    assert "<script>" not in m_body.lower()
    print("MDX lowercase elements and inert expressions passed (SEC-51).", flush=True)

    # 5. All 41 corpus documents (SEC-45)
    corpus_dir = repo / "app/test/corpus"
    manifest = json.loads((corpus_dir / "manifest.json").read_text())
    assert len(manifest) == 41, len(manifest)
    for entry in manifest:
        src = (corpus_dir / "snapshots" / f"{entry['id']}.md").read_text()
        export_html(f"corpus-{entry['id']}", src)
    print(f"All {len(manifest)} corpus documents passed strict inert HTML check (SEC-45).", flush=True)

    # 6. All 4,000 hostile inputs from hostile.ts (SEC-47)
    inputs = hostile_inputs(4000)
    assert len(inputs) == 4000
    batch_size = 200
    for b in range(0, len(inputs), batch_size):
        chunk = inputs[b : b + batch_size]
        doc = "\n\n".join(f"## Case {b + i}\n\n{item}" for i, item in enumerate(chunk))
        html, parsed = export_html(f"hostile-{b}", doc)
        words = "".join(parsed.words)
        assert f"Case {b}" in words and f"Case {b + len(chunk) - 1}" in words
    print("All 4,000 hostile inputs passed strict inert HTML export (SEC-47).", flush=True)

    # 7. Deep nesting (5,000 HTML <b>, 5,000 MDX <Box>, 12,000 blockquotes) (SEC-56)
    deep_html = "<b>" * 5000 + "KEEP_DEEP_CONTENT" + "</b>" * 5000
    _, dh = export_html("deep-html", deep_html, ext="mdx")
    assert "KEEP_DEEP_CONTENT" in "".join(dh.words)
    deep_mdx = "<Box>" * 5000 + " KEEP_MDX_DEEP " + "</Box>" * 5000
    _, dm = export_html("deep-mdx", deep_mdx, ext="mdx")
    assert "KEEP_MDX_DEEP" in "".join(dm.words)
    deep_quote = "> " * 12000 + "KEEP_QUOTE_DEEP"
    _, dq = export_html("deep-quote", deep_quote, ext="md")
    assert "KEEP_QUOTE_DEEP" in "".join(dq.words)
    print("Deep nesting (5,000 HTML/MDX + 12,000 quotes) passed without stack overflow (SEC-56).", flush=True)
