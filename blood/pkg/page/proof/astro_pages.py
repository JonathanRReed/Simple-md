"""Static Astro props and children, local declarations and literal demo links."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from lxml import html
import os
import sys

assert os.environ["MAC_SLOT_HELD"]
binary=Path(sys.argv[1]).resolve()
with TemporaryDirectory() as temp:
    root=Path(temp)
    components=root / "src/components"
    components.mkdir(parents=True)
    (root / "astro.config.mjs").write_text("export default {}")
    (root / "docs.json").write_text('{"pages":{"guide.mdx":"https://example.org/trips","other.mdx":"https://example.org/other"}}')
    (components / "Trip.astro").write_text("""---
interface Props {
  city: string
}
const { city } = Astro.props
---
<section><h3>Visit {city}</h3><slot /><p>Allow two days.</p></section>""")
    (components / "Live.astro").write_text("""---
const result = run()
---
<p>HIDDEN_RESULT {result}</p>""")
    page=root / "guide.mdx"
    raw="""import Trip from '@/components/Trip.astro'
import Live from '@components/Live.astro'

<Trip city="York">

Take the **train**.

</Trip>

<PackageManagerCommand command="npm install trip" />

<Live />

<Demo data={sample} />

<Hero title="Walk" supportingText="By the river" primaryButton={{text: "Register", url: "/book/"}} />

<Button text="Start" />

<Card title="Coast" teaser="At sunset" authorName="Smith" date="Today" />
"""
    page.write_text(raw)
    out=root/"article.html"
    env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=temp)
    subprocess.run([binary,"--headless-render",page,out,"--html"],env=env,timeout=12,check=True)
    a=html.parse(str(out)).xpath("//article")[0]
    assert not a.xpath(".//button|.//script|.//iframe|.//object")
    for t in a.xpath(".//details"):
        t.drop_tree()
    visible=a.text_content()
    for word in ["Visit York","Take the train.","Allow two days.","npm install trip","Interactive example","By the river","Register","Start","At sunset","Smith","Today"]:
        assert word in visible,(word,visible[:550])
    assert "HIDDEN_RESULT" not in visible and "run()" not in visible
    assert a.xpath(".//a[@href='https://example.org/trips']") and not a.xpath(".//a[@href='https://example.org/other']")
    assert page.read_text()==raw
    print("Static Astro text and slots, author props, command, demo link and dynamic fallback passed")
