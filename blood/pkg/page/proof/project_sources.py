"""Read inert project snippets from a generated project and check the whole export."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys
from lxml import html

assert os.environ["MAC_SLOT_HELD"]
binary = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    project = root / "trips"
    docs = project / "docs"
    here = docs / "notes"
    for path in [here, project / ".git", docs / "snippets", project / "src", project / "examples", docs / "src/components"]:
        path.mkdir(parents=True, exist_ok=True)
    (project / ".git/HEAD").write_text("ref: refs/heads/main\n")
    (docs / "astro.config.mjs").write_text("export default {}")
    (docs / "snippets/one.mdx").write_text("import Next from '/snippets/two.md'\n\nRead **this**.\n\n<Next />")
    (docs / "snippets/two.md").write_text("Then **this**.")
    (project / "examples/route.ts").write_text('const name = "<script>Map</script>"')
    (project / "src/line.ts").write_text("const trip = 'Coast'")
    (project / "src/fields.ts").write_text("export type Fields = { direction: string; }")
    (docs / "route.md").write_text("End of the line.")
    (root / "outside.ts").write_text("EXTERNAL_FILE")
    (here / "link.ts").symlink_to(root / "outside.ts")
    page = here / "guide.mdx"

    def render(key, raw):
        page.write_text(raw)
        out = root / (key + ".html")
        env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(project), SIMPLEMD_BLOOD_HOME=str(root / "profile"))
        subprocess.run([binary, "--headless-render", page, out, "--html"], timeout=15, check=True, env=env)
        assert page.read_text() == raw
        article = html.parse(str(out)).xpath("//article")[0]
        assert "EXTERNAL_FILE" not in article.text_content()
        assert not article.xpath(".//script|.//iframe|.//button|.//object")
        for el in article.xpath(".//details[not(@open)]"):
            el.drop_tree()
        return article

    a = render("files", """import Header from '/snippets/one.mdx'
import route from '../../examples/route.ts?raw'
import line from '/src/line.ts'
import type { Fields } from '../../src/fields.ts'
import End from '../route.md'
import Outside from '../../../outside.ts?raw'
import Link from './link.ts?raw'

<Header />

<Code lang="ts" code={route} />

<Code code={line} />

<PropsTable props={Fields} />

<End />

<Code code={Outside} />

<Code code={Link} />
""")
    text = a.text_content()
    pos = 0
    for word in ("Read this.", "Then this.", "route.ts", "<script>Map</script>", "line.ts", "Coast", "direction", "End of the line."):
        assert word in text[pos:], (word, text[:420])
        pos = text.index(word, pos) + len(word)
    assert len(a.xpath(".//pre/code")) == 2
    print("Rooted Markdown, nested snippets, parent source, types and literal code passed")
