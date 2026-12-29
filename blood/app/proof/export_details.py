"""Read back metadata and force both sides of the exclusive publication race."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    note = root/"Trip.md"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=tmp)
    def output(kind, success=True):
        dest = root/("Trip."+kind)
        dest.unlink(missing_ok=True)
        result = subprocess.run([exe,"export",note,"--format",kind,"-o",dest],
                                env=env,capture_output=True,timeout=15)
        assert result.returncode == (0 if success else 1), result
        assert dest.exists()==success
        return dest

    for raw,want in [("language: 'fr-ca'","fr-CA"),("language: it\nlang: zh-hant-tw-u-ca-gregory","zh-Hant-TW"),
                     ("lang: [fr]","en"),("lang: zz","en"),("lang: fr-"+("abcde-"*11)+"abcde","en"),
                     ('lang: en" onclick="go','en')]:
        note.write_text(f"---\n{raw}\n---\nText")
        html = output("html").read_text()
        assert f'<html lang="{want}">' in html, html[:90]
    for paper,size in [("a4","595.28 x 841.89"),("letter","612 x 792")]:
        (root/"config").write_text("paper-size="+paper)
        note.write_text("---\ntitle: Ferry crossing\n---\n# Heading")
        info = subprocess.check_output(["pdfinfo",output("pdf")],text=True)
        assert "Title:".ljust(17)+"Ferry crossing" in info and size in info,info
    print("language, title and paper overrides passed",flush=True)

    for i,size in enumerate([25,25,14]):
        image = root/f"{i}.png"
        shutil.copyfile("spikes/page/moon.png",image)
        with image.open("ab") as f:
            f.truncate(size*1024*1024)
    os.link(root/"0.png",root/"alias.png")
    note.write_text("".join(f"![{i}]({i}.png)\n\n" for i in (0,1,2,"alias")))
    assert output("html").read_text().count("data:image/png")==4
    with (root/"2.png").open("ab") as f:
        f.write(b"x")
    for kind in ("html","pdf"):
        output(kind,False)
    print("64 MiB unique image bytes with aliases and one byte over passed",flush=True)

    advice=b"Choose a new name" if (sys.platform=="win32" or os.getenv("SIMPLEMD_WINE_CLI")) else b"--force"
    dest=root/"race.html"
    args=[exe,"export",note,"--format","html","-o",dest]
    note.write_text("# Wait\n\n"+("Ferry crossing.\n\n"*2500))
    with subprocess.Popen(args,env=env,stderr=subprocess.PIPE) as proc:
        end=time.monotonic()+8
        while not list(root.glob(".simplemd.*")):
            assert proc.poll() is None and time.monotonic()<end
        with dest.open("x") as f:
            f.write("winner")
        assert advice in proc.communicate(timeout=12)[1] and proc.returncode==1
    note.write_bytes(b"\x00")
    assert advice in subprocess.run(args,env=env,capture_output=True).stderr
    assert dest.read_text()=="winner" and not list(root.glob(".simplemd.*"))
    print("preflight and competing writer passed")
