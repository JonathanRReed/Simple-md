"""Build one mixed native context and export inert local and remote candidates."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    picture=root/"local.png"
    picture.write_bytes((Path(__file__).resolve().parents[2]/"spikes/page/moon.png").read_bytes())
    profile=root/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\nspellcheck=true\nremote-images=false\n")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
    if sys.platform=="win32" or os.getenv("SIMPLEMD_WINE_CLI"):
        words=root/"words.txt"
        words.write_text("a\nhere\nmoon\n")
        env["SIMPLEMD_BLOOD_WORDLIST"]=str(words)
    note=root/"Note.md"
    text="A qzxvvqzxvv here.\n\n![Moon](local.png)"
    note.write_text(text)
    steps=root/"steps"
    steps.write_text("\n".join([f"open {note}","menu 84","reader-idle","writing-select 2 12",
        "spelling-pass","source-at 5","context-mixed javascript:invalid","carets 2,12",
        "menu 203","learned qzxvvqzxvv","carets 2,12"]))
    run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=15,capture_output=True,text=True)
    assert not run.returncode,run.stderr[-600:]
    assert note.read_text()==text
    print("Private dictionary, spelling, selection and image survived a refused link")
    page=root/"Article.md"
    page.write_text('![remote](HTTP:/127.0.0.1/markdown.png)\n\n'
                    '<picture><source srcset="http:127.0.0.1/picture.png 2x"><img alt="local" src="local.png"></picture>\n\n'
                    '<video src="HtTp:///127.0.0.1/video.mp4"></video>\n\n'
                    '![boat](https://127.0.0.1/boat.png)\n\n![river](//127.0.0.1/river.png)')
    out=root/"page.html"
    subprocess.run([sys.argv[1],"export",page,"--format=html","-o",out],env=env,timeout=15,check=True)
    article=out.read_text().split("<article>",1)[1].split("</article>",1)[0]
    assert "127.0.0.1" not in article and "srcset=" not in article,article[:550]
    assert 'src="data:image/png;base64,' in article and "local" in article,article[:550]
    print("Static output kept local fallback and removed every remote candidate")
