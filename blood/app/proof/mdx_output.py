"""Check inert MDX with generated inputs, including the exact fallback source."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

assert os.environ.get("MAC_SLOT_HELD")
binary = Path(sys.argv[1]).resolve()

class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.body = False
        self.text = ""
        self.tags = set()

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.body = True
        if self.body:
            self.tags.add(tag)

    def handle_data(self, data):
        if self.body:
            self.text += data

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    def render(name, text):
        source = root/(name+".MDX")
        source.write_text(text)
        output = root/(name+".html")
        subprocess.run([binary,"--headless-render",source,output,"--html"],check=True,timeout=8)
        article = Article()
        article.feed(output.read_text())
        assert not {"script","iframe","chart","img","object","button"} & article.tags
        assert source.read_text() == text
        return article

    sample = Path("app/proof/components.mdx").read_text()
    a = render("normal",sample)
    for word in ["import { Chart }","export const count","Callout","Plan","bold","{count + 1}","data={[1,2,3]}"]:
        assert word in a.text, a.text
    assert "strong" in a.tags and "code" in a.tags
    b = render("broken","Before\n\n<Chart data={\n\nAfter")
    assert "Line 3" in b.text and "<Chart data={" in b.text and "After" in b.text, b.text
    deep = "<Box>"*129+"still here"+"</Box>"*129
    c = render("nested",deep)
    assert "Nested MDX shown as source" in c.text and deep in c.text, c.text[:140]
    steps = root/"steps"
    nested = root/"nested.MDX"
    steps.write_text(f"open {nested}\nmenu 51\ntype fixed\nmenu 52\nmenu 7\nquit?\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"settings"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root.resolve()))
    subprocess.run([binary,"--headless-drive",steps],env=env,check=True,timeout=10)
    assert nested.read_text()=="fixed"+deep
    marker = root/"ran"
    module = root/"present.mjs"
    module.write_text(f"import {{writeFileSync}} from 'node:fs'; writeFileSync('{marker}', 'import');")
    present = render("present", f"import './present.mjs'\n\nexport const result = require('node:fs').writeFileSync('{marker}', 'export')\n\nStill here.")
    assert "Still here." in present.text and not marker.exists()
    render("unsafe",f"import './missing'\n\nexport const x = Bun.write('{marker}', 'oops')\n\n{{Bun.write('{marker}', 'oops')}}\n\n<Chart src={{fetch('https://example.invalid')}} />")
    assert not marker.exists()
    pdf = root/"read.pdf"
    plain = subprocess.check_output([binary,"--headless-render",root/"normal.MDX",pdf,"--pdf"],timeout=10)
    assert pdf.read_bytes().startswith(b"%PDF-")
    for word in [b"Chart", b"Field notes", b"bold", b"count + 1"]:
        assert word in plain, plain
    print("MDX escaped HTML, nested fallback, diagnostics, inert code and PDF page text passed")
