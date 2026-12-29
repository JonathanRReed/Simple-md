"""Check Astro routes, link diagnostics and unsaved references without a Web view."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    site=root/"site"
    notes=site/"notes"
    notes.mkdir(parents=True)
    (site/"astro.config.mjs").write_text("import fs from 'node:fs'; fs.writeFileSync("+repr(str(root/"ran"))+",'ran')")
    for path,text in [("src/content/blog/pier.md","# Dock\n\n# Dock"),("src/pages/about/index.mdx","# About"),
                      ("public/map.png","map"),("notes/peer.md",'# First\n\n# First\n\n<a id="pier"></a>')]:
        path=site/path
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(text)
    (root/"outside.md").write_text("# Outside")
    (notes/"escape.md").symlink_to(root/"outside.md")
    (root/"profile").mkdir()
    (root/"profile/config").write_text("autosave = false\n")
    steps=root/"steps"

    def check(text,*actions):
        source=notes/f"case-{len(text)}.md"
        source.write_bytes(text.encode("utf-8"))
        steps.write_text("\n".join([f"open {source}",*actions]))
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
            timeout=12,capture_output=True,text=True)
        assert not result.returncode,(result.stderr[-500:],actions)
        assert source.read_text()==text and not (root/"ran").exists()

    check("[story](/blog/pier#dock-1) [page](/about/#about) ![map](/map.png)\n\n[bad](/blog/pier#absent) [bad](/about/#missing) ![bad](/absent.png)",
          "menu 98","link-state complete","choices /blog/pier#absent|/about/#missing|/absent.png","hints Heading · L3|Heading · L3|Picture · L3")
    check("[escape](escape.md#outside) [up](../../outside.md) [missing](gone.md)",
          "menu 98","link-state incomplete","choices gone.md","hints File · L1")
    text="# Local\n\n[ref][key] [peer](peer.md#pier) [ok](#local)\n\n[key]: peer.md#first-1\n\nEnd"
    check(text,"menu 98","link-state complete","choices","key 27 0","menu 51",
          f"writing-select {len(text)} {len(text)}","private-paste [new](missing.md) [bad](peer.md#none)","menu 162",
          "menu 98","link-state complete","choices missing.md|peer.md#none","hints File · L7|Heading · L7",
          "type peer","choices peer.md#none","hints Heading · L7","key 27 0","menu 54","menu 98","choices")
    check(" ".join(f"[item](bad{i}.md)" for i in range(201)),"menu 98","link-state incomplete",
          "choices "+"|".join(f"bad{i}.md" for i in range(200)))
    print("Astro collections and pages, grants, buffer references, filtering and limits passed")
