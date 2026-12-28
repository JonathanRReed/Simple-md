"""Read generated headings and author anchors back from standalone HTML."""
from html.parser import HTMLParser
from pathlib import Path
import os
import subprocess
import sys
import tempfile

class Names(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[]
        self.refs=[]
    def handle_starttag(self,tag,attrs):
        fields=dict(attrs)
        if "id" in fields: self.ids.append(fields["id"])
        if "href" in fields: self.refs.append(fields["href"])

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    def render(text,ext="md"):
        note=root/("example."+ext)
        out=root/"example.html"
        out.unlink(missing_ok=True)
        note.write_text(text)
        subprocess.run([sys.argv[1],"export",note,"--format=html","-o",out],env=env,timeout=12,check=True)
        return out.read_text()
    for count in [2,1,2]:
        html=render('<a id="dock"></a>\n\n'*count+'# Pier\n\n[Dock](#dock) [Pier](#pier)')
        names=Names()
        names.feed(html)
        assert names.ids==(["user-content-dock","user-content-dock-1"][:count]+["pier"]),names.ids
        assert names.refs==["#user-content-dock","#pier"],names.refs
    html=render('# User content dock\n\n<a id="dock"></a>\n\n[Dock](#dock)')
    names=Names()
    names.feed(html)
    assert names.ids==["user-content-dock","user-content-dock-1"] and names.refs==["#user-content-dock-1"]
    print("Author references, repeated ids, deletion and heading collisions passed",flush=True)

    body="<Box>"*5000+" Innermost text. "+" </Box>"*5000
    html=render(body,"mdx")
    assert "Innermost" in html
    steps=root/"steps"
    steps.write_text(f"open {root}/example.mdx\nmenu 13\nmenu 10\nsay\nmenu 14\ntype Innermost\nmatch 1 0\nsay\nat Innermost")
    run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=12,capture_output=True,text=True)
    assert run.returncode==0 and "Innermost text." in run.stderr.split(" copied [",1)[0],run.stderr[-120:]
    print("The reader and the HTML export retained text inside 5000 JSX elements")
