"""Compare inert native output for examples from github-fidelity.test.ts."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()


def article(raw, suffix="md"):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        note = root/("sample."+suffix)
        out = root/"sample.html"
        note.write_text(raw)
        subprocess.run([exe,"export",note,"--format=html","-o",out],check=True,
                       env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home"),
                                SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),timeout=10)
        return out.read_text().split("<article>",1)[1].split("</article>",1)[0]


cases = [
    ("details", "<details open>\n<summary>Start</summary>\n\n**Pier** and *river*\n\n</details>"),
    ("strike", "~one~ ~~two~~ ~**bold**~ ~mismatch~~ ~~~literal~~~"),
    ("math", r"$$\mathbf{x} = 1.$$ :eqlabel:`eq_x`" + "\n\nThe value $$x^2$$ is inline."),
    ("currency", r"$\sqrt{\$4} = 2$ and \$4."),
    ("emphasis", r"$\text{*sample* and **bold**} + \$4$ with *literal emphasis*"),
    ("link",r"[$5](https://example.com/?price=\$5)$"),
    ("code",r"$5 and `a\$b`$"),
    ("price",r"$5 and $10 or \$4."),
    ("xmpp","xmpp:foo@bar.baz/txt@bin.com and foo@bar.baz"),
    ("info","```math extra\nx\n```"),
    ("emoji",":smile: :it: :label: :+1: :octocat: :unknown:\n\n`:smile:`\n\n<code>:smile:</code>"),
    ("slug","# [Hello](next.md) **world** `code` <em>text</em> ![omit](a.png) :smile:\n\n# 😄\n\n# 😄\n\n# Café\n\n# Café\n\n# Café-1\n\n# A　B"),
    ("urls",'"quotes" -- --- ...\n\n<www.example.org> www.example.org/a(b)). a.b-c_d@a_b.example.org. http://localhost:3000\n\nexample.org a@b.c- a@b.c_ `www.code.org` [www.label.org](next.md)'),
    ("notes","# Footnote label\n\nA[^b] again[^b] then B[^a].\n\n[^a]: Alpha\n[^b]: Bravo"),
    ("table","| a | b |\n| :--- | ---: |\n| `x\\|y` | **value**    | extra |\n| only |\n"),
]
for entity in ["&amp;", "&#38;", "&#x26;"]:
    cases.append(("query",f'See https://example.com/?first=1{entity}second=2" now.'))
for first, rest in [("> ","> "),("- > ","  > "),("- ","  ")]:
    cases.append(("container",first+"| a | b |\n"+rest+"| --- | --- |\n"+rest+"| alpha  | bravo  |"))


def check(key, html):
    expected = {
        "details": ["Start", "<strong>Pier</strong> and <em>river</em>"],
        "strike": ["<s>one</s> <s>two</s> <s><strong>bold</strong></s> ~mismatch~~ ~~~literal~~~"],
        "math": [r"<p>$$\mathbf{x} = 1.$$ :eqlabel:", '>x^2</code> is inline.'],
        "currency": [r'<code class="math-inline">\sqrt{\$4} = 2</code> and $4.'],
        "emphasis": [r'<code class="math-inline">\text{*sample* and **bold**} + \$4</code> with <em>literal emphasis</em>'],
        "link": ['href="https://example.com/?price=$5">$5</a>$'],
        "code": [r'$5 and <code>a\$b</code>$'],
        "price": ['<p>$5 and $10 or $4.</p>'],
        "xmpp": ["xmpp:foo@bar.baz/txt@bin.com and", 'href="mailto:foo@bar.baz"'],
        "info": ["<pre><code", ">x</code></pre>"],
        "emoji": ["😄 🇮🇹 🏷️ 👍 :octocat: :unknown:", "<code>:smile:</code></p><p><code>:smile:</code>"],
        "urls": ["&quot;quotes&quot; -- --- ...","<code>www.code.org</code>"],
        "notes": ['id="footnote-label"', '<section aria-label="Footnotes">', 'id="note:1"><p>Bravo</p>', 'id="note:2"><p>Alpha</p>'],
        "table": ["<code>x|y</code>", "<strong>value</strong>   </td>", '<td style="text-align:left">only</td><td></td>'],
        "container": ["<td>alpha </td><td>bravo </td>"],
        "query": ['href="https://example.com/?first=1&amp;second=2">https://example.com/?first=1&amp;second=2</a>&quot; now.'],
        "slug": [],
    }
    for token in expected[key]:
        assert token in html, (key, token, html)
    if key=="slug":
        assert re.findall(r'<h1 id="([^"]*)"',html)==["hello-world-code-text--","","-1","café","café-1","café-1-1","ab"],html
    if key=="urls":
        assert re.findall('href="([^"]*)"',html)==["http://www.example.org","http://www.example.org/a(b)","mailto:a.b-c_d@a_b.example.org","http://localhost:3000"]
    if key=="notes":
        ids=re.findall(' id="([^"]*)"',html)
        assert len(set(ids))==len(ids)
        assert html.count("data-footnote-backref")==3 and html.index("Bravo")<html.index("Alpha")
        assert all(target in ids for target in re.findall('href="#([^"]*)"',html))
    if key=="table":
        assert "extra" not in html


if __name__=="__main__":
    assert os.getenv("MAC_SLOT_HELD")
    for key, sample in cases:
        check(key,article(sample))
    print(len(cases),"GitHub rendering examples passed")
