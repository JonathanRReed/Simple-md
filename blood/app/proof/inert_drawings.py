"""Hostile Mermaid and TeX must leave only plain drawings in the exported page."""
from html.parser import HTMLParser
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
BAD = '</text></svg><script>go()</script><img src=x onerror=go()>'
Q = BAD.replace('"', "#quot;")
DIAGRAMS = [
    f'flowchart LR\n  A["{Q}"] -->|"{Q}"| B["fine"]\n  subgraph S["{Q}"]\n    C\n  end',
    'flowchart LR\n  A[Pier] --> B\n  click A "javascript:go()" "tip"\n  click B href "https://example.invalid/go"\n  click B call go()',
    'flowchart LR\n  A[Pier] --> B\n  style A fill:url(https://example.invalid/x),stroke:red\n  classDef x fill:#fff\\" onload=\\"go(),color:red\n  class B x\n  linkStyle 0 stroke:red\\"/><script>go()</script>',
    f'---\ntitle: "{BAD}"\n---\nflowchart LR\n  accTitle: {BAD}\n  accDescr: {BAD}\n  A --> B',
    f'sequenceDiagram\n  participant A as {BAD}\n  A->>B: {BAD}\n  Note over A,B: {BAD}\n  link A: Go @ javascript:go()',
    f'pie title {BAD}\n  "{Q}" : 3\n  "B" : 4',
    f'gantt\n  title {BAD}\n  section {BAD}\n  {BAD} :a, 2026-01-01, 3d\n  click a href "javascript:go()"',
    f'classDiagram\n  class A["{Q}"]\n  A : +{BAD}\n  A --> B : {BAD}\n  link A "javascript:go()"',
    f'stateDiagram-v2\n  state "{Q}" as A\n  A --> B : {BAD}',
    f'erDiagram\n  A ||--o{{ B : "{Q}"\n  A {{\n    string x "{Q}"\n  }}',
    f'mindmap\n  root(({BAD}))\n    {BAD}\n    ::icon(x" onload="go())',
    f'timeline\n  title {BAD}\n  {BAD} : {BAD}',
    f'journey\n  title {BAD}\n  section {BAD}\n    {BAD}: 5: {BAD}',
    f'quadrantChart\n  title {BAD}\n  x-axis {BAD} --> {BAD}\n  "{Q}": [0.3, 0.6]',
    f'sankey-beta\n\n"{BAD}",B,10',
    f'packet-beta\n0-15: "{Q}"\n16-31: "x"',
    f'kanban\n  a["{Q}"]\n    b["{Q}"]',
    f'gitGraph\n  commit id: "{Q}" tag: "{Q}"\n  branch x\n  commit',
    f'xychart-beta\n  title "{Q}"\n  x-axis ["{Q}", b]\n  bar [1, 2]',
    f'block-beta\n  a["{Q}"] b',
    f'architecture-beta\n  group g(cloud)["{Q}"]\n  service s(server)[{BAD}] in g',
    f'C4Context\n  title {BAD}\n  Person(a, "{Q}", "{Q}", $link="javascript:go()")',
    f'requirementDiagram\n  requirement r {{\n    id: 1\n    text: "{Q}"\n  }}',
]
FORMULAS = [r'\text{</mtext></math><script>go()</script>}', r'\href{javascript:go()}{x}+1', r'\color{red" onload="go()}x',
            r'\textcolor{#f00;background:url(x)}{y}', r'a<b>c&d', r'\url{https://example.invalid/x}', r'\frac{\text{"\'><img src=x onerror=go()>}}{2}',
            r'''\frac{\text{"'><img src=x onerror=go()>}}{2}''',
            r'\htmlData{x=1}{y}', r'\includegraphics{https://example.invalid/x.png}', r'\tag{<script>go()</script>} z']
TAGS = {"svg","g","path","rect","circle","ellipse","line","polyline","polygon","text","tspan","defs","marker","title","desc",
        "math","mrow","mi","mn","mo","mtext","mspace","mfrac","msqrt","mroot","msub","msup","msubsup","munder","mover","munderover",
        "mtable","mtr","mtd","mstyle","menclose","mmultiscripts","mprescripts","none","mpadded","mphantom",
        "html","head","meta","style","body","article","main","pre","code","p","h1","h2","a","br","div","span","section"}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.drawn = self.maths = self.annotations = 0
        self.in_math = self.semantics = False
        self.tex = None

    def handle_data(self, data):
        if self.tex is not None:
            self.tex += data

    def handle_endtag(self, tag):
        if self.tex is not None:
            assert tag == "annotation" and self.tex in FORMULAS, (tag,self.tex)
            self.annotations += 1
            self.tex = None
        elif tag == "semantics":
            assert self.semantics
            self.semantics = False
        elif tag == "math":
            assert self.in_math and not self.semantics and self.annotations == self.maths
            self.in_math = False

    def handle_starttag(self, tag, attrs):
        assert self.tex is None, ("markup in TeX annotation", tag)
        if tag == "semantics":
            assert self.in_math and not self.semantics and not attrs
            self.semantics = True
            return
        if tag == "annotation":
            assert self.semantics and attrs == [("encoding","application/x-tex")]
            self.tex = ""
            return
        if tag == "math":
            assert not self.in_math
            self.in_math = True
        assert tag in TAGS, (tag, attrs)
        self.drawn += tag == "svg"
        self.maths += tag == "math"
        for key, value in attrs:
            low = (value or "").lower()
            assert not key.startswith("on") and key not in {"src","srcset","action","xlink:href","href"}, (tag, key, value)
            assert "javascript" not in low and "url(h" not in low and "url(x" not in low and "<" not in low, (tag, key, value)
            assert "http" not in low or key.startswith("xmlns"), (tag, key, value)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Drawings.md"
    note.write_text("# Drawings\n\n"+"\n\n".join(f"```mermaid\n{d}\n```" for d in DIAGRAMS)
                    +"\n\n"+"\n\n".join(f"$$\n{f}\n$$" for f in FORMULAS))
    out = root/"Drawings.html"
    run = subprocess.run([sys.argv[1], "export", note, "--format=html", "-o", out], capture_output=True, text=True, timeout=20,
                         env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    assert not run.returncode, run.stderr[-600:]
    text = out.read_text()
    page = Page()
    page.feed(text)
    page.close()
    assert not page.in_math and page.annotations == page.maths
    if len(sys.argv) > 2: Path(sys.argv[2]).write_text(text)
    assert page.drawn >= 15 and page.maths >= 3, (page.drawn, page.maths)
    print(f"{page.drawn} of {len(DIAGRAMS)} hostile drawings and {page.maths} of {len(FORMULAS)} formulas exported, nothing active")
