"""Use a disposable repository. Only the headless renderer reads its files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from lxml import html
import os
import shutil
import subprocess
import sys

assert os.environ["MAC_SLOT_HELD"]
binary = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    site = root / "project"
    folder = site / "docs/posts"
    for path in [folder, site / ".git", site / "includes", site / "docs/_snippets",
                 site / "docs/public/images", site / "docs/static/images", folder / "child"]:
        path.mkdir(parents=True, exist_ok=True)
    (site / ".git/HEAD").write_text("ref: refs/heads/main\n")
    (site / "includes/beta.mdx").write_text("<Alert>Beta release</Alert>")
    (site / "docs/_snippets/run.md").write_text('```ts filename="run.ts"\nstart()\n```')
    (folder / "child/stop.md").write_text("Stop here")
    (root / "outside.md").write_text("OUTSIDE_SENTINEL")
    (site / "includes/alias.md").symlink_to(root / "outside.md")
    (site / "docs/public/alias").symlink_to(root)
    for path in [site / "docs/public/images/p.png", site / "docs/static/images/s.png",
                 site / "docs/static/images/d.png", folder / "child/image.png", root / "outside.png"]:
        shutil.copyfile("spikes/page/moon.png", path)
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    page = folder / "guide.mdx"

    def render(label, source):
        page.write_text(source)
        dest = root / (label + ".html")
        subprocess.run([binary, "--headless-render", page, dest, "--html"], check=True, env=env, timeout=15)
        assert page.read_text() == source
        a = html.parse(str(dest)).xpath("//article")[0]
        assert not a.xpath(".//iframe|.//script|.//object|.//button")
        assert all(url.startswith("data:image/png;base64,") for url in a.xpath(".//@src"))
        for t in a.xpath(".//details"):
            t.drop_tree()
        assert "OUTSIDE_SENTINEL" not in a.text_content()
        return a

    article = render("imports", '''<Include name="beta.mdx" />

<CodeSnippets path="run.md" />

@include "./child/stop.md"

@include "@global/beta.mdx"

<Include name="alias.md" />

<Include name="../../outside.md" />''')
    words = article.text_content()
    assert words.count("Beta release") == 2 and words.index("run.ts") < words.index("start()") < words.index("Stop here"), words
    partials = site / "docs/_partials/setup"
    partials.mkdir(parents=True)
    (partials / "begin.mdx").write_text("Board at **Gate six**.")
    words = render("partial", """Before.

<Include src="_partials/setup/begin" />

After.""").text_content()
    assert words.index("Before.") < words.index("Gate six") < words.index("After.")
    (site / "docs/package.json").write_text("{}")
    images = """import Moon from './child/image.png'

<Image src={Moon} alt="Local" />

![Public](/images/p.png)

<img
  src={useBaseUrl('images/d.png')}
  alt="Site"
/>

![Static](/images/s.png)

![Escape](/alias/outside.png)

<Image src={useBaseUrl('../outside.png')} alt="Parent" />

<img src={load('images/p.png')} alt="Call" />
"""
    a = render("images", images)
    assert a.xpath(".//img/@alt") == ["Local", "Public", "Site", "Static"], a.xpath(".//img/@alt")
    (site / ".git/HEAD").unlink()
    (site / ".git").rmdir()
    assert render("no-grant", images).xpath(".//img/@alt") == ["Local"]
    print("Project snippets, includes, pictures, symlink and package boundaries passed")
