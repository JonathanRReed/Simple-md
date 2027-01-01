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

    (project / "src/Trip.ts").write_text("""/** Journeys by **train**.
 * @example
 * ```ts
 * const t = new Trip()
 * ```
 */
export class Trip {
  /** Book from a station. */
  public static book(city: string) { return "BODY_NOT_DOCUMENTATION" }
  /** Book this ticket. */
  public book() { return "BODY_NOT_DOCUMENTATION" }
}
export namespace Trip {
  /** Ticket preferences. */
  export interface Settings {
    /** A valid city. */
    origin: string
  }
}
""")
    refs = ["Trip:class", "Trip.book:member(1)", "Trip#book:member(1)", "Trip.Settings:interface"]
    raw = "\n\n".join(f'<DocBlock canonicalReference="@local/guide!{ref}" />' for ref in refs)
    raw = raw.replace('Trip.book:member(1)"', 'Trip.book:member(1)" displayName="Trip.reserve"')
    a = render("descriptions", raw + '\n\n<FunctionDetails canonicalReference="@local/guide!Trip.wrong:member(1)" />')
    text = a.text_content()
    pos = 0
    for word in ["Journeys by train.", "const t = new Trip()", "Trip.reserve", "Book from a station.", "Book this ticket.", "Ticket preferences.", "A valid city."]:
        assert word in text[pos:], (word, text[:420])
        pos = text.index(word, pos) + len(word)
    assert a.xpath(".//strong[text()='train']") and a.xpath(".//pre/code")
    assert "BODY_NOT_DOCUMENTATION" not in text and "wrong" in text
    print("Class, static and instance member comments, typed fields and examples passed")

    a = render("unmodified", """import route from '../../examples/route.ts?raw'

<Code code={route.replace("Map", "Changed")} />
""")
    assert "Original source" in a.text_content()
    assert a.xpath(".//pre/code[contains(., 'Map')]") and "Changed" not in a.text_content()
    print("The raw source remains unmodified and the transformation never runs")

    (docs / "src/components/Fare.tsx").write_text(
        'export function Fare({city}: {city:string}) { const text = `Ride to ${city}`; return <p>{text}</p> }')
    (docs / "src/components/Intro.mdx").write_text("First **stop**.")
    (docs / "src/other.txt").write_text("Literal <not-jsx>.")
    a = render("site-imports", """import { Fare } from '~/components/Fare'
import Intro from '@components/Intro.mdx'
import Source from '!!raw-loader!@site/../examples/route.ts'
import Text from '@site/src/other.txt'
import Outside from '!!raw-loader!@site/../../outside.ts'
import Alias from '!!raw-loader!@site/notes/link.ts'

<Intro />

<Fare city="York" />

<Snippet source={Source} />

<CollapsibleCode src={Source} showLines={[1,2]} />

<Text />

<Snippet source={Outside} />

<Snippet source={Alias} />""")
    assert "First stop." in a.text_content() and "Ride to York" in a.text_content(), a.text_content()
    assert len(a.xpath(".//pre/code[contains(., 'Map')]")) == 2, a.text_content()
    assert "Literal <not-jsx>." in a.text_content() and not a.xpath(".//not-jsx")
    assert "Original source" in a.text_content()
    print("Site aliases, named components, text and original source passed")
