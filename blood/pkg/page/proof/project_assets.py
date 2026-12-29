"""Check root image resolution through the normal file and export services."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from lxml import html


assert os.environ["MAC_SLOT_HELD"]
with TemporaryDirectory() as d:
    root = Path(d)
    project = root / "project"
    folder = project / "docs/guide"
    folder.mkdir(parents=True)
    (project / "package.json").write_text("{}")
    for area in ("images", "img", "assets", "other"):
        (project / area).mkdir()
        shutil.copyfile("spikes/page/moon.png", project / area / "moon.png")
    (project / "images/alias.png").symlink_to(project / "other/moon.png")
    (project / "images/.secret").mkdir()
    shutil.copyfile("spikes/page/moon.png", project / "images/.secret/moon.png")
    doc = folder / "note.mdx"
    raw = "\n\n".join(f"![{label}](/{label}/moon.png)" for label in ("images", "img", "assets", "other"))
    raw += "\n\n![Link](/images/alias.png)\n\n![Outside](/images/../other/moon.png)"
    raw += "\n\n![Hidden](/images/.secret/moon.png)\n\n![Encoded](/images/%2esecret/moon.png)"
    doc.write_text(raw)

    def export(key):
        path = root / (key + ".html")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(project))
        subprocess.run([sys.argv[1], "--headless-render", doc, path, "--html"], check=True, timeout=5, env=env)
        assert doc.read_text() == raw
        return html.parse(str(path)).xpath("//article//img/@alt")

    assert export("package") == []
    (project / ".git").mkdir()
    (project / ".git/HEAD").write_text("ref: refs/heads/main\n")
    assert export("repository") == ["images", "img", "assets"]
    print("Only the three project asset directories supplied pictures.")

    for area in ("docs/assets", "docs/guide/img", "docs/other/img", "static/img"):
        (project / area).mkdir(parents=True)
        shutil.copyfile("spikes/page/moon.png", project / area / "sun.png")
    raw = """import Sun from '@site/static/img/sun.png'

<Image img={Sun} alt="Imported" />

<img src={useBaseUrl('/img/sun.png')} alt="URL" />

![Doc assets](/assets/sun.png)

![Section](/guide/img/sun.png)

![Unrelated](/other/img/sun.png)
"""
    doc.write_text(raw)
    assert export("aliases") == ["Imported", "URL", "Doc assets", "Section"]
    print("Named static images, site URLs and document section assets passed.")
