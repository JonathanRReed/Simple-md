"""Render the GitHub heading, footnote, theme and formula fixtures offline."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

from lxml import html

assert os.environ["MAC_SLOT_HELD"]
binary = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=Path("build").resolve()) as tmp:
    root = Path(tmp)
    note = root/"note.md"
    shutil.copyfile("spikes/page/moon.png", root/"moon.png")
    shutil.copyfile("spikes/page/wave.svg", root/"wave.svg")

    def render(raw, theme="light", kind="png"):
        note.write_text(raw)
        out = root/("out."+kind)
        out.unlink(missing_ok=True)
        args = ["--theme", theme, "--width", "720", "--height", "980"] if kind=="png" else ["--html"]
        subprocess.run([binary, "--headless-render", note, out, *args], check=True,
                       timeout=15, stderr=subprocess.PIPE)
        assert note.read_text() == raw
        if kind=="png":
            return out.read_bytes()
        return html.parse(str(out)).xpath("//article")[0]

    source = """<picture><source media="(prefers-color-scheme: dark) and (min-width: 0px)" srcset="moon.png"><source media="(prefers-color-scheme: light)" srcset="wave.svg"><img src="absent.png"></picture>

![dark](moon.png#gh-dark-mode-only) ![light](wave.svg#gh-light-mode-only)

"""
    body = """<h1>Raw <em>heading</em></h1>

# Same

<h2>Same</h2>

# Same

Note[^a], repeated[^a].

[^a]: Footnote
"""
    for theme, file in [("dark","moon.png"),("light","wave.svg")]:
        control = '<img src="'+file+'">'
        assert render(source+body, theme)==render(control+source[source.index("\n"):]+body, theme)
    a = render(source+body,kind="html")
    assert a.xpath(".//h1/@id|.//h2/@id")==["raw-heading","same","same-1","same-2"]
    assert a.xpath(".//a[@data-footnote-ref]/@href")==["#note:1","#note:1"]
    back = a.xpath(".//a[@data-footnote-backref]/@href")
    assert len(set(back))==2 and all(ref[1:] in a.xpath(".//@id") for ref in back)
    # The page has both. Its style shows one, by the reader's screen.
    assert [(i.get("alt"),i.get("class")) for i in a.xpath(".//img[@alt='light' or @alt='dark']")]==[("dark","night"),("light","day")]
    print("Mixed heading IDs, theme sources, fragment visibility and both note links passed",flush=True)

    formulas = r"""Inline $x$ and $`\sqrt{\$4}`$.

$$
\begin{matrix}1 & 2 \\ 3 & 4\end{matrix}
$$

```math
\sqrt{x+2}
```

Escaped \$x\$ and `$y$`.

<code>$z$</code>

$\newcommand{\trip}{x}\trip$

$\trip$

$\href{https://example.org}{unsafe}$
"""
    a = render(formulas,kind="html")
    assert [s.strip() for s in a.xpath(".//code[@class='math-display']/text()")]==[
        r"\begin{matrix}1 & 2 \\ 3 & 4\end{matrix}",r"\sqrt{x+2}"]
    assert a.xpath(".//code[@class='math-inline']/text()")==[
        "x",r"\sqrt{\$4}",r"\newcommand{\trip}{x}\trip",r"\trip",r"\href{https://example.org}{unsafe}"]
    assert "Escaped $x$" in a.text_content() and not a.xpath(".//a")
    assert a.xpath(".//code[not(@class)]/text()")==["$y$","$z$"]
    assert render(r"$\newcommand{\trip}{x}\trip$")==render("$x$")
    assert render(r"$\trip$")!=render("$x$")
    print("Inline, display, fenced and backtick math, escaped dollars and isolated macros passed")

    (root/".git").mkdir()
    (root/"peer.md").write_text("# Correct")
    (root/"blocked.md").symlink_to(root/"peer.md")
    note.write_text("[Good](peer.md#correct)\n\n[Absent](none.md)\n\n[Bad](peer.md#missing)\n\n"
                    "[Denied](blocked.md#correct)\n\n[Outside](../out.md)")
    steps = root/"steps"
    steps.write_text(f"""open {note}
menu 98
link-state incomplete
choices none.md|peer.md#missing
hints File · L3|Heading · L5
picker-label Local links · 2 blocked
type blocked
choices blocked.md#correct|../out.md
hints Blocked · L7|Blocked · L9
key 27 0
menu 98
link-state incomplete
type out.md
choices ../out.md
hints Blocked · L9
""")
    subprocess.run([binary,"--headless-drive",steps],check=True,timeout=15,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"settings"),
                            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"))
    print("Broken, blocked and missing heading results keep lines and filter by target")

    a = render('---\ntitle: Test\ntags: [one, two]\nnested: {key: "<img onerror=x>"}\n---\nBody',kind="html")
    assert a.xpath(".//th[text()='title']/following-sibling::td/text()")==["Test"]
    assert a.xpath(".//td//td/div/text()")==["one","two"]
    assert not a.xpath(".//img") and "<img onerror=x>" in a.text_content()
    a = render("---\na: &a [*a]\nb: [*a, *a]\n---\nBody",kind="html")
    assert a.xpath(".//pre/text()")==["&a [*a]","[*a, *a]"]
    print("Metadata lists, escaped objects and literal cyclic aliases passed")
