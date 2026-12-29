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
    (site / "docs/public/.secret").mkdir(parents=True, exist_ok=True)
    shutil.copyfile("spikes/page/moon.png", site / "docs/public/.secret/p.png")
    (site / ".env").write_text("OUTSIDE_SENTINEL")
    (site / ".env.md").write_text("OUTSIDE_SENTINEL")
    (site / ".git/config").write_text("OUTSIDE_SENTINEL")
    os.link(root / "outside.md", folder / "hard.md")
    hidden = """import Env from '../../.env?raw'
import EnvMd from '../../.env.md'
import GitCfg from '../../.git/config?raw'
import Hard from './hard.md'

<Env />

<EnvMd />

<GitCfg />

<Hard />

![Hidden](/.secret/p.png)

![Encoded](/%2esecret/p.png)
"""
    assert render("hidden", hidden).xpath(".//img/@alt") == []
    (site / ".git/HEAD").unlink()
    (site / ".git/config").unlink()
    (site / ".git").rmdir()
    assert render("no-grant", images).xpath(".//img/@alt") == ["Local"]

    # A project marker in the home directory (even under a different Unicode form)
    # must never grant access to siblings from a subfolder note.
    fake_home = root / "caf\u00e9"
    sub = fake_home / "downloads/stranger"
    sub.mkdir(parents=True)
    (fake_home / ".git").mkdir()
    (fake_home / ".git/HEAD").write_text("ref: refs/heads/main\n")
    (fake_home / "private.md").write_text("HOME_SECRET")
    stranger = sub / "note.mdx"
    stranger.write_text("import S from '../../private.md'\n\n<S />\n")
    home_env = dict(os.environ, HOME=str(fake_home), SIMPLEMD_BLOOD_HOME=str(root / "profile2"))
    home_env.pop("SIMPLEMD_BLOOD_EDIT_ONLY", None)
    nfd_note = Path(str(stranger).replace("caf\u00e9", "cafe\u0301"))
    out_home = root / "home.html"
    subprocess.run([binary, "--headless-render", nfd_note if nfd_note.exists() else stranger, out_home, "--html"],
                   check=True, env=home_env, timeout=15)
    assert "HOME_SECRET" not in out_home.read_text()
    print("Project snippets, includes, pictures, symlink and package boundaries passed")
