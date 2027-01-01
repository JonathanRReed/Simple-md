"""A marker in the home folder opens nothing beside the note, also when HOME is a link. Large pictures stay out."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    real, link, site = root/"people/ann", root/"ann", root/"people/ann/site"
    for folder in (real/"notes", site/"notes"):
        folder.mkdir(parents=True)
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(real), str(link))
    else:
        link.symlink_to(real, target_is_directory=True)
    for folder in (real, site):
        (folder/".git").mkdir()
        (folder/".git/HEAD").write_text("ref: refs/heads/main\n")
        (folder/"shared.md").write_text("Words from above.\n")
        Image.new("RGB", (30, 26), "#a12233").save(folder/"above.png")
        (folder/"notes/note.mdx").write_text(
            'import Shared from "../shared.md"\n\nOwn words.\n\n<Shared />\n\n![above](../above.png)\n')

    def render(note, home):
        out = root/"out.html"
        out.unlink(missing_ok=True)
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
        subprocess.run([sys.argv[1], "--headless-render", note, out, "--html"], env=env, cwd=site, check=True, timeout=15, capture_output=True)
        return out.read_text()

    for note in (real/"notes/note.mdx", link/"notes/note.mdx"):
        for home in (real, link, real/"notes", link/"missing"):
            page = render(note, home)
            assert "Own words." in page, page[-400:]
            assert "Words from above." not in page and "data:image/png" not in page, (note, home)
    # A project below the home folder still opens its own files.
    for home in (real, link, ".", f"{site}/.."):
        page = render(site/"notes/note.mdx", home)
        assert "Words from above." in page and "data:image/png" in page, home

    # The largest SVG that opens, and one byte more. Windows has its own small reader.
    most = 262144 if sys.platform == "win32" else 8*1024*1024 - 1
    picture = '<svg xmlns="http://www.w3.org/2000/svg" width="30" height="26"><rect width="30" height="26" fill="#a12233"/></svg>'
    (site/"notes/large.mdx").write_text("Own words.\n\n![large](large.svg)\n")
    for size, shown in ((len(picture), True), (most, True), (most + 1, False)):
        (site/"notes/large.svg").write_text(picture + " "*(size - len(picture)))
        assert ("data:image/" in render(site/"notes/large.mdx", real)) == shown, size
print("Home folders, links to them and large pictures passed")
