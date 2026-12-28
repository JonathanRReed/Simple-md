"""Exercise literal data in a disposable document and its imported child."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from lxml import html

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=Path("build").resolve()) as temp:
    root = Path(temp)
    project = root/"project"
    project.mkdir()
    nested = project/"nested"
    nested.mkdir()
    (nested/"guide.mdx").write_text("import Region from './region.json'\n\n## {Region.city}\n")
    (nested/"region.json").write_text(json.dumps({"city":"Montréal"}))
    (project/"trips.json").write_text(json.dumps({"label":"Walk <b>here</b>", "active":{"id":34}}))
    (root/"outside.json").write_text('{"key":"OUTSIDE_TRAP"}')
    (project/"alias.json").symlink_to(root/"outside.json")
    (project/"wrong.json").write_text('{"key":"BROKEN_TRAP"} invalid')
    (project/"large.json").write_text('{"key":"LARGE_TRAP"}'+' '*131072)
    source = project/"page.mdx"
    raw = """import Trips from './trips.json'
import Guide from './nested/guide.mdx'
import Wrong from './wrong.json'
import Large from './large.json'
import Alias from './alias.json'
import Outside from './../outside.json'
export const stops = [
 {name:'River',miles:3},
 {name:'Mill',miles:8}
]
export const title = 'Tuesday'

# {Trips.label}

Route {Trips.active.id}

<Guide />

<Steps><Step title={title}>Pack lunch.</Step></Steps>

{stops.map((stop) => (<li key={stop.name}>{stop.name} ({stop.miles} miles)</li>))}

{stops.map(s => <li>{s.name.toUpperCase()}</li>)}

{Wrong.key} {Large.key} {Alias.key} {Outside.key}

<Market title={"Pears"}>Keep **cold**.</Market>

<Fragment set:html={"<pre><code>Line 2: stop &amp; look<script>BAD_TRAP</script></code></pre>"} />

<APIInstallSection href="https://example.org/setup" />

<details open className="ignored">

<summary>Trip notes</summary>

**Bring water.**

</details>
"""
    source.write_bytes(raw.replace("\n","\r\n").encode())
    original = {p:p.read_bytes() for p in project.rglob("*") if p.is_file()}
    for kind in ("html", "pdf"):
        dest = root/("out."+kind)
        data = subprocess.check_output([exe, "--headless-render", source, dest, "--"+kind], timeout=15)
        if kind=="html":
            article = html.parse(str(dest)).xpath("//article")[0]
            assert not article.xpath(".//script|.//b|.//iframe|.//button|.//object")
            assert article.xpath(".//details[@open and not(@class)]//strong[text()='Bring water.']")
            for tag in article.xpath(".//details"):
                tag.drop_tree()
            assert article.xpath(".//strong[text()='cold']")
            assert article.xpath(".//a[@href='https://example.org/setup']/text()")==["Installation"] or article.xpath(".//a[@href='https://example.org/setup']//small[text()='Installation']")
            text = article.text_content()
        else:
            text = data.decode()
        for word in ("Walk <b>here</b>", "Route 34", "Montréal", "Tuesday", "River (3 miles)",
                     "Mill (8 miles)", "Generated list", "Market", "Pears", "cold", "Line 2: stop & look", "Installation"):
            assert word in text, (word, text[:800])
        assert "_TRAP" not in text and "toUpperCase" not in text
        assert all(p.read_bytes()==raw for p,raw in original.items())
print("Nested imports, inert JSON, fields, literal lists, unsupported calls and source bytes passed")
