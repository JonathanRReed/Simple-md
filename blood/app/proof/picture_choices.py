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
    blocked = chip("file:///blocked.png")
    assert chip("https://example.invalid/blocked.png") != blocked
    assert blocked!=missing!=chip("absent.png","Other")
    assert missing==chip("missing/child.png")
    for path in ["alias.png","../outside.png","x"*8193,"file:///missing.png"]:
        assert chip(path)==blocked,path[:40]
    denied = folder/"denied.png"
    shutil.copyfile(folder/"a,b.png",denied)
    denied.chmod(0)
    try:
        assert not os.access(denied,os.R_OK) and chip("denied.png")==blocked
    finally:
        denied.chmod(0o600)
    # A long query exercises the URL limit without exceeding the OS path limit.
    exact = "gone.png?"+"𐐨"*4091+"a"
    assert len(exact.encode("utf-16-le")) == 8192*2
    assert chip(exact)==missing and chip(exact+"a")==blocked
    assert chip("/a,b.png")==chip("a,b.png")!=blocked
    (Path("build")/"picture-states.png").write_bytes(render("# Pier\n\n![West ferry](missing.png)\n\n![East ferry](../outside.png)"))
    # The user may open a note through a linked folder. Its pictures and imports still belong to it.
    (folder/"part.mdx").write_text("Ferry times\n")
    direct = {kind: render(selected,kind=kind) for kind in ("png","html")}
    parts = folder/"parts.mdx"
    parts.write_text('import Part from "./part.mdx"\n\n<Part />\n')
    def see(file):
        (root/"part.png").unlink(missing_ok=True)
        subprocess.run([sys.argv[1],"--headless-render",file,root/"part.png"],env=env,stdout=subprocess.DEVNULL,check=True,timeout=8)
        return (root/"part.png").read_bytes()
    imported = see(parts)
    parts.write_text('import Part from "./gone.mdx"\n\n<Part />\n')
    assert imported!=see(parts)
    parts.write_text('import Part from "./part.mdx"\n\n<Part />\n')
    (root/"linked").symlink_to(folder)
    real, note = note, root/"linked"/"art.md"
    assert {kind: render(selected,kind=kind) for kind in direct}==direct
    assert chip("alias.png")==chip("../outside.png")==blocked
    assert see(root/"linked"/"parts.mdx")==imported
    print("linked folder keeps pictures and imports, links below it stay blocked",flush=True)
    note = real
    print("blocked, missing, alt text and rooted artwork passed")
