"""Render one generated MDX document by path and by escaped local URL."""
from base64 import b64decode
from io import BytesIO
from pathlib import Path
from PIL import Image
import os
import re
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    project = root/"site"
    folder = project/"space # %"
    public = project/"public/images"
    folder.mkdir(parents=True)
    public.mkdir(parents=True)
    (project/"astro.config.mjs").touch()
    colors = ["#a12233","#22a133","#2233a1","#881133"]
    for file,color in zip([project/"image.png", public/"x.png", folder/"a # %.png", root/"outside.png"], colors):
        Image.new("RGB",(30,26),color).save(file)
    note = folder/"note.mdx"
    body = """<Card>

**Safe** {run()}

</Card>

![local](../image.png)

<img src="/images/x.png" />

![next](a%20%23%20%25.png)

![outside](../../outside.png)"""
    note.write_text(body)
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    dest = root/"result.html"
    def render(address):
        dest.unlink(missing_ok=True)
        return subprocess.run([sys.argv[1],"--headless-render",address,dest,"--html"],
                              env=env,capture_output=True,timeout=12)
    for address in [note,note.as_uri(),note.as_uri().replace("file:///","file://localhost/")]:
        result = render(address)
        assert not result.returncode, (address,result.stderr[-300:])
        html = dest.read_text().split("<article>")[1].split("</article>")[0]
        assert "<strong>Safe</strong>" in html and "run()" in html and "<script" not in html,html[:500]
        data = re.findall(r'data:image/png;base64,([^"]+)',html)
        pixels = [Image.open(BytesIO(b64decode(d))).convert("RGB").getpixel((3,3)) for d in data]
        assert len(pixels)==3 and all(rgb.index(max(rgb))==i for i,rgb in enumerate(pixels)), (pixels,html[:450])
        assert "outside" in html and str(root) not in html
    assert render(note.as_uri().replace("file:///","file://remote/")).returncode
    assert render(note.as_uri().replace("/note.mdx","%2Fnote.mdx")).returncode
    assert note.read_text()==body
print("Escaped document URL, MDX, sibling, parent, public and outside images passed")
