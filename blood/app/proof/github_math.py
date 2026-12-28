"""Check source annotations and isolation on the GitHub math fixture."""
import os
import re
from xml.etree import ElementTree
from github_writing import article

assert os.environ["MAC_SLOT_HELD"]
matrix = r"\begin{matrix}1 & 2 \\ 3 & 4\end{matrix}"
raw = r"""Inline $x$ and $`\sqrt{\$4}`$.

$$
MATRIX
$$

```math
\sqrt{x+2}
```

Escaped \$x\$ and `$y$`.

<code>$z$</code>

$\newcommand{\myvar}{7}\myvar$

$\myvar$

The value $$x^2$$ is inline.

$\text{<script>}$

$\href{https://example.org}{unsafe}$"""
html = article(raw.replace("MATRIX", matrix))
assert "<a " not in html and "<script" not in html, html
assert "Escaped $x$ and" in html and "<code>$y$</code>" in html and "$z$" in html
assert r'<code class="math-inline">\myvar</code>' in html
math = [ElementTree.fromstring(m) for m in re.findall(r"<math .*?</math>", html, re.S)]
expected = [("inline","x"), ("inline",r"\sqrt{\$4}"), ("block",matrix), ("block",r"\sqrt{x+2}"),
            ("inline",r"\newcommand{\myvar}{7}\myvar"), ("inline","x^2"), ("inline",r"\text{<script>}")]
assert len(math) == len(expected), html
ns = "{http://www.w3.org/1998/Math/MathML}"
for m, (mode, source) in zip(math,expected):
    assert m.get("display") == mode
    body, annotation = m.find(ns+"semantics")
    assert body.tag == ns+"mrow" and len(body)
    assert annotation.tag == ns+"annotation" and annotation.get("encoding") == "application/x-tex"
    assert annotation.text == source, (annotation.text, source)
assert math[2].find(".//"+ns+"mtable") is not None
assert "7" in "".join(math[4][0][0].itertext())
print("GitHub math forms retain their TeX and isolate definitions")
