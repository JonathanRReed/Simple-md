"""Read small literal components, JSON and type declarations as data."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from lxml import html

assert os.environ["MAC_SLOT_HELD"]
binary = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    site = root / "site"
    site.mkdir()
    (site / ".git").mkdir()
    (site / ".git/HEAD").write_text("ref: refs/heads/main\n")
    (site / "Notice.tsx").write_text("""export default function Notice({ title, children }) {
        return (<section><h2>{title}</h2><p>Read this.</p>{children}<footer>End note.</footer></section>)
    }""")
    (site / "Small.jsx").write_text("export default function Small(props) { return <span>Welcome {props.city}!</span> }")
    (site / "MapDemo.tsx").write_text('''import { Map } from "./ui"
export const MapDemo = () => {
  return (<Map name="Hudson" />)
}''')
    (site / "StateDemo.tsx").write_text("export default function StateDemo() { const a = useState(0); return <b>HIDE_STATE</b> }")
    (site / "Call.jsx").write_text("export default function Call() { return <b>{run('HIDE_CALL')}</b> }")
    (site / "Unknown.jsx").write_text("export default function Unknown() { return <button onClick={send}>HIDE_ACTION</button> }")
    (site / "Huge.jsx").write_text("export default function Huge() { return <b>" + "HIDE_SIZE" * 18000 + "</b> }")
    (root / "Away.tsx").write_text("export default function Away() { return <b>HIDE_ESCAPE</b> }")
    (site / "Escape.tsx").symlink_to(root / "Away.tsx")
    (site / "types.ts").write_text("export type Options = {\n  city: string;\n  miles?: number;\n}\n")
    (site / "fields.json").write_text('[{"name":"arrival","type":"string","description":"Check in"}]')
    page = site / "doc.mdx"
    raw = """import Notice from './Notice.tsx'
import Small from './Small.jsx'
import MapDemo from './MapDemo.tsx'
import StateDemo from './StateDemo.tsx'
import Unknown from './Unknown.jsx'
import Call from './Call.jsx'
import Escape from './Escape.tsx'
import Huge from './Huge.jsx'
import Fields from './fields.json'
import type { Options } from './types.ts'

Before.

<Notice title="Travel">

Keep **this child**.

</Notice>

<Small city="York" />

<MapDemo />

<StateDemo />

<Call />

<Unknown />

<Huge />

<Escape />

<PropsTable props={Options} />

<PropertiesTable content={Fields} />

After.
"""
    page.write_text(raw)
    original = {p: p.read_bytes() for p in site.rglob("*") if p.is_file()}
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(site))
    out = root / "article.html"
    subprocess.run([binary, "--headless-render", page, out, "--html"], env=env, timeout=15, check=True)
    article = html.parse(str(out)).xpath("//article")[0]
    assert not article.xpath(".//script|.//iframe|.//button|.//object|.//map")
    for node in article.xpath(".//details"):
        node.drop_tree()
    text = article.text_content()
    order = ["Before.", "Travel", "Read this.", "this child", "End note.", "Welcome York!",
             "MapDemo.tsx", "Hudson", "StateDemo", "Call", "Unknown", "Huge", "Escape",
             "city", "miles", "arrival", "Check in", "After."]
    pos = 0
    for word in order:
        assert word in text[pos:], (word, text[:500])
        pos = text.index(word, pos) + len(word)
    assert len(article.xpath(".//table")) == 2 and article.xpath(".//pre/code[contains(., 'Hudson')]")
    assert article.xpath(".//strong[text()='this child']") and "HIDE_" not in out.read_text()
    assert all(p.read_bytes() == data for p, data in original.items())
    print("Literal component text, children, demo source, type and JSON tables and inert fallbacks passed")

    # The nearest package sits below the Git root. Its parent repository
    # owns one examples directory, while the site has a second one.
    docs = site / "apps/guide/content"
    docs.mkdir(parents=True)
    (docs.parent / "package.json").write_text("{}")
    for path, label in (("apps/guide/examples/base/button.tsx", "Press me"),
                        ("apps/compositions/src/examples/tip.tsx", "Try me")):
        file = site / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f'export default function Demo() {{ return <button>{label}</button> }}')
    page = docs / "examples.mdx"
    page.write_text("""<ComponentPreview styleName="base-blue" name="button" />

<ExampleTabs name="tip" />

<ExampleTabs name="../hidden" />
""")
    out = root / "examples.html"
    subprocess.run([binary, "--headless-render", page, out, "--html"], env=env, timeout=15, check=True)
    a = html.parse(str(out)).xpath("//article")[0]
    assert not a.xpath(".//button")
    examples = a.xpath(".//pre/code")
    assert len(examples) == 2, a.text_content()[:300]
    assert "Press me" in examples[0].text_content() and "Try me" in examples[1].text_content()
    print("Both site and repository example directories passed")

    (site / "apps/guide/Shared.jsx").write_text("export default function Shared(props) { return <p>Ticket for {props.name}</p> }")
    (site / "apps/guide/Help.md").write_text("Travel via **Dover**.")
    (site / "apps/guide/alias.jsx").symlink_to(root / "Away.tsx")
    (docs / "Banner.tsx").write_text("export default function Banner() { return <span>Local ticket</span> }")
    page.write_text("""import Shared from '../Shared.jsx'
import Help from '../Help.md'
import Banner from './Banner'
import Escape from '../alias.jsx'
import Outside from '../../../../Away.tsx'

<Shared name="Jo" />

<Help />

<Banner />

<Escape />

<Outside />
""")
    out = root / "relative.html"
    subprocess.run([binary, "--headless-render", page, out, "--html"], env=env, timeout=15, check=True)
    a = html.parse(str(out)).xpath("//article")[0]
    assert "Ticket for Jo" in a.text_content() and a.xpath(".//strong[text()='Dover']") and "Local ticket" in a.text_content()
    assert "HIDE_" not in out.read_text()
    print("Explicit parents stayed in the checkout, and an extensionless component remained data")
