"""Check nested raw lists, responsive images and GitHub Markdown in one article."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from lxml import html

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory(dir=Path("build").resolve()) as tmp:
    root = Path(tmp)
    note = root/"readme.md"
    note.write_text(r"""<h2 align="center">Lookouts</h2>

<ol start="4"><li>Camp<ul><li>North</li><li>South</li></ul></li><li>Trail</li></ol>
<ul><li>River</li></ul><ul><li>Hill</li></ul>

<p align="right"><a href="https://example.org/"><img alt="Build status" src="absent.png"> Latest</a></p>

<picture align="center"><img src="missing.png" alt="Cloud"></picture>

<img src="absent.png" align="right" alt="Moon">

| Name | Cost |
| :--- | ---: |
| Food | 12 |

$x *y + \$4$ z*

$\text{*sample* and **bold**} + \$4$ with *literal emphasis*
""")
    out = root/"out.html"
    subprocess.run([sys.argv[1],"--headless-render",note,out,"--html"],check=True,timeout=15)
    article = html.parse(str(out)).xpath("//article")[0]
    assert article.xpath("./h2[@style='text-align:center']/text()")==["Lookouts"]
    assert article.xpath("./ol[@start='4']/li/text()")==["Camp","Trail"]
    assert article.xpath("./ol/li[1]/ul/li/text()")==["North","South"]
    assert len(article.xpath("./ul"))==2
    assert len(article.xpath("./p[@style='text-align:right']/a[@href='https://example.org/']"))==1
    assert "Build status" in article.text_content()
    assert article.xpath("./p[@style='text-align:center']//*[text()='Cloud']")
    assert article.xpath("./p[@style='text-align:right']//*[text()='Moon']")
    assert article.xpath(".//td[@style='text-align:right']/text()")==["12"]
    assert article.xpath(".//em/text()")==["y + $4$ z","literal emphasis"]
    assert article.xpath(".//code/text()")==[r"\text{*sample* and **bold**} + \$4"]
    print("Lists, alignment, offline badge link and paired and crossing emphasis passed")
