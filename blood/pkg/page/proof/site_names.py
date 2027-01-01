"""A name imported from the site means that one file, never a namesake elsewhere."""
from base64 import b64decode
from io import BytesIO
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

from lxml import html
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
RIGHT, WRONG = (0, 0, 255), (255, 0, 0)
with TemporaryDirectory() as d:
    root = Path(d).resolve()
    project = root / "project"

    def text(path, words):
        (project / path).parent.mkdir(parents=True, exist_ok=True)
        (project / path).write_text(words)

    def picture(path, color):
        (project / path).parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (20, 20), color).save(project / path)

    def render(path, raw):
        text(path, raw)
        dest = root / "out.html"
        dest.unlink(missing_ok=True)
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
        subprocess.run([sys.argv[1], "--headless-render", project / path, dest, "--html"], env=env, check=True, timeout=5)
        assert (project / path).read_text() == raw
        article = html.parse(str(dest)).xpath("//article")[0]
        colors = [Image.open(BytesIO(b64decode(src.split(",")[1]))).convert("RGB").getpixel((9, 9))
                  for src in article.xpath(".//img/@src")]
        return article.text_content(), colors

    text(".git/HEAD", "ref: refs/heads/main\n")
    text("docs/guide.md", "Named guide")
    text("docs/docs/guide.md", "Other guide")
    text("src/components/Note.mdx", "Named note")
    text("docs/src/components/Note.mdx", "Other note")
    words, _ = render("docs/v3/page.mdx", """import Guide from '@site/docs/guide.md'
import Note from '@/components/Note.mdx'

<Guide />

<Note />""")
    assert "Named guide" in words and "Named note" in words and "Other" not in words, words
    text("site/package.json", "{}")
    text("docs/only.md", "Other site")
    words, _ = render("site/docs/page.mdx", "import Only from '@site/docs/only.md'\n\n<Only />")
    assert "Other site" not in words and "Missing /docs/only.md" in words, words
    print("Aliases read the named file and no namesake.")

    picture("static/logo.png", RIGHT)
    picture("static/map.png", RIGHT)
    picture("docs/v3/logo.png", WRONG)
    picture("public/map.png", WRONG)
    picture("public/none.png", WRONG)
    _, colors = render("docs/v3/page.mdx", """import Logo from '@site/static/logo.png'
import Map from '@site/static/map.png'
import None from '@site/static/none.png'

<Image src={Logo} alt="Logo" />

<Image img={Map} alt="Map" />

<Image src={None} alt="None" />""")
    assert colors == [RIGHT, RIGHT], colors
    print("Static names show the picture in the static folder only.")

    named = "import Map from '@site/static/map.png'\n\n<Image src={Map} alt='Map' />"
    _, colors = render("site/docs/page.mdx", named)
    assert colors == [], colors
    picture("site/static/map.png", WRONG)
    _, colors = render("site/docs/page.mdx", named)
    assert colors == [WRONG], colors
    print("A nested site uses its own static folder even when the repository has a namesake.")

    picture("docs/_partials/pic.png", RIGHT)
    picture("docs/v3/_partials/pic.png", WRONG)
    text("docs/_partials/part.mdx", "![Part](pic.png)")
    picture("includes/trip/pic.png", RIGHT)
    picture("docs/v3/trip/pic.png", WRONG)
    text("includes/trip/part.mdx", "![Trip](pic.png)")
    text("docs/v3/near/part.mdx", "![Near](pic.png)")
    picture("docs/v3/near/pic.png", RIGHT)
    _, colors = render("docs/v3/page.mdx", """<Partial path="part.mdx" />

<Include name="trip/part.mdx" />

<Include name="near/part.mdx" />""")
    assert colors == [RIGHT] * 3, colors
    print("Pictures in an included file come from its own folder.")

    picture("site/public/img/photo.png", RIGHT)
    picture("site/static/img/photo.png", WRONG)
    picture("site/src/assets/photo.png", RIGHT)
    picture("site/public/img/no.png", WRONG)
    picture("site/static/img/only.png", RIGHT)
    picture("site/public/site/img/both.png", RIGHT)
    picture("site/public/img/both.png", WRONG)
    (project / "site/public/img/link.png").symlink_to(project / "public/map.png")
    (project / "site/public/out").symlink_to(project / "public")
    _, colors = render("site/docs/page.mdx", """import Photo from '@/public/img/photo.png'
import Asset from '~/assets/photo.png'
import Missing from '@site/static/img/no.png'
import Escaped from '@/public/../static/img/photo.png'
import Encoded from '~/assets/%252e%252e/photo.png'

<Image src={Photo} />

<Image src={Asset} />

<Image src={Missing} />

<Image src={Escaped} />

<Image src={Encoded} />

![Base](/site/img/photo.png)

![Static](/site/img/only.png)

![Original](/site/img/both.png)

![Wrong](/unrelated/img/photo.png)

![File](/site/img/link.png)

![Folder](/site/out/map.png)

![Escape](/site/%2e%2e/static/img/photo.png)
""")
    assert colors == [RIGHT]*5, colors
    print("Site prefixes, exact picture aliases, namesakes and links passed.")

    # A package can shadow the project marker, but never grants access
    # by itself. Resolve only leading parent steps, never a sibling project.
    picture("site/docs/images/trip.png", RIGHT)
    picture("site/docs/assets/extra.png", WRONG)
    (project/"site/docs/images/jump").symlink_to(project/"site/docs/assets")
    _, colors = render("site/docs/v2/page.mdx", """![Parent](../images/trip.png)

![Dot parent](./../images/trip.png)

![Middle link](../images/jump/extra.png)

![Encoded](../images/%2e%2e/assets/extra.png)

![Encoded twice](../images/%252e%252e/assets/extra.png)

![Above](../../../../project/site/docs/assets/extra.png)
""")
    assert colors == [RIGHT, RIGHT], colors

    picture("documentation/assets/port.jpg", RIGHT)
    picture("unrelated/assets/wrong.png", WRONG)
    picture("documentation/assets/brand/ship.png", RIGHT)
    _, colors = render("documentation/guides/docs/components/page.mdx", """<Image src="/port.jpg" alt="Port" />

<Image src="/brand/ship.png" alt="Ship" />

<Image src="/wrong.png" />

<Image src="/other/../port.jpg" />
""")
    assert len(colors) == 2 and colors[0][2] > 245 and colors[1] == RIGHT, colors

    picture("public/images/signal.png", RIGHT)
    picture("images/head.png", RIGHT)
    picture("docs/guide/images/head.png", WRONG)
    text("_snippets/top.mdx", "![Root](/images/head.png)\n\n![Hidden](/.secret/key.png)")
    _, colors = render("docs/guide/page.mdx", """![Route](/docs/images/signal.png)

![Other](/wrong/images/signal.png)

<Snippet file="top.mdx" />""")
    assert colors == [RIGHT, RIGHT], colors
    (project/".git/HEAD").unlink()
    (project/".git").rmdir()
    _, colors = render("site/docs/v2/page.mdx", "![Denied](../images/trip.png)")
    assert colors == [], colors
    print("Project parents, asset roots, route prefixes and imported site pictures passed.")
