"""Generated project roots only. Exercise the screen and both static outputs."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    site=root/"site"
    folder=site/"src"/"posts"
    public=site/"public"
    outside=root/"other"
    for path in (folder,public,outside):
        path.mkdir(parents=True)
    for path in (public/"Map.png",outside/"Map.png",site/"Local.png"):
        Image.new("RGB",(120,80),"green").save(path)
    (site/"astro.config.mjs").touch()
    (public/"Other").symlink_to(outside,target_is_directory=True)
    (folder/"public").symlink_to(outside,target_is_directory=True)
    env=dict(os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
    steps=root/"steps"
    def check(name,url,expected):
        note=folder/(name+".md")
        body=f"![Route]({url})"
        note.write_text(body)
        expected_steps=["reader-idle","menu 49","picture "+Path(url).name,"key 27 0","web-output loaded"] if expected else ["reader-idle","no-image","web-output missing"]
        steps.write_text("\n".join([f"open {note}",*expected_steps]))
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=10)
        assert not result.returncode,(name,result.stderr[-450:])
        assert note.read_text()==body
    sibling=folder/"Landing.mdx"
    sibling.write_text("Harbor")
    link=folder/"Trip.mdx"
    link.write_text("[Sibling](./Landing.mdx)")
    steps.write_text(f"open {link}\nat Sibling\nclick\nsource-bytes Harbor\npane-path {sibling}\n")
    p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=10)
    assert not p.returncode,p.stderr[-500:]
    check("Root","/Map.png",True)
    check("Relative","Map.png",False)
    check("Nested","/Other/Map.png",False)
    check("Project","../../Local.png",True)
    check("Outside","../../../other/Map.png",False)
    public.rename(site/"original")
    public.symlink_to(outside,target_is_directory=True)
    check("Alias","/Map.png",False)
    print("Astro root, relative names, project siblings and symlink refusals passed for screen, HTML and PDF.")
