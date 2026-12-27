"""Compare selected artwork with explicit references in light and dark renders."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp,SIMPLEMD_BLOOD_DRAW="cpu")
    folder = root/"notes"
    folder.mkdir()
    note = folder/"art.md"
    shutil.copyfile("spikes/page/moon.png",folder/"a,b.png")
    shutil.copyfile(folder/"a,b.png",root/"outside.png")
    (folder/"alias.png").symlink_to(root/"outside.png")
    def render(markdown, mode="light", kind="png", width=850):
        note.write_text(markdown+"\n")
        dest = root/("view."+kind)
        dest.unlink(missing_ok=True)
        options = ["--theme",mode,"--width",str(width),"--height","480"] if kind=="png" else ["--"+kind]
        subprocess.run([sys.argv[1],"--headless-render",note,dest,*options],env=env,
                       stdout=subprocess.DEVNULL,check=True,timeout=8)
        return dest.read_bytes()

    src = '<img src="gone.png" alt="Pier" width="140">'
    selected = src.replace("gone","a,b")
    responsive = '<picture><source media="(prefers-color-scheme: light) and (min-width: 350px)" srcset="bad 2zz, gone.png 1x, a,b.png 2x">'+src+'</picture>'
    assert render(responsive)==render(selected)!=render(src)
    assert render(responsive,"dark")==render(src,"dark")!=render(selected,"dark")
    assert render(responsive,width=310)==render(src,width=310)
    assert render(src.replace("src=", 'srcset="gone.png 140w, a,b.png 280w" src='))==render(selected)
    for kind in ("html","pdf"):
        data = render(responsive,kind=kind)
        assert b"gone.png" not in data and b"a,b.png" not in data
        if kind=="html":
            assert b'data:image/png;base64,' in data
        else:
            assert b" image " in subprocess.check_output(["pdfimages","-list",root/"view.pdf"])
    print("light and dark, responsive widths, srcset and paper passed",flush=True)

    def chip(path, alt="Pier"):
        return render(f"![{alt}]({path})")
    missing = chip("absent.png")
    blocked = chip("https://example.invalid/blocked.png")
    assert blocked!=missing!=chip("absent.png","Other")
    assert missing==chip("missing/child.png")
    for path in ["alias.png","../outside.png","x"*8193,"file:///missing.png"]:
        assert chip(path)==blocked,path[:40]
    assert chip("/a,b.png")==chip("a,b.png")!=blocked
    (Path("build")/"picture-states.png").write_bytes(render("# Pier\n\n![West ferry](missing.png)\n\n![East ferry](../outside.png)"))
    print("blocked, missing, alt text and rooted artwork passed")
