"""Generated recents, keyboard navigation, folder traversal and mode changes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp).resolve()
    root=base/"Drafts"
    nested=root/"Maps"
    nested.mkdir(parents=True)
    profile=base/"profile"
    profile.mkdir()
    a,b,c=root/"A.md",root/"B.md",nested/"B.md"
    a.write_text("# One")
    b.write_bytes("# Two\n\n## Three".encode("utf-8"))
    c.write_text("# Map")
    (profile/"state").write_text("".join(f"recent = 0 0 {path}\n" for path in (a,b,c)))
    steps=base/"steps"
    steps.write_text("""welcome A.md|B.md|B.md
key 63233 0
key 63233 0
key 13 0
source-bytes # Two␊␊## Three
menu 37
choices A.md|B.md|Maps
type maps
key 13 0
choices Back to Drafts|B.md
key 13 0
choices A.md|B.md|Maps
menu 51
choices A.md|B.md|Maps
menu 34
type three
key 13 0
carets 7,7
menu 59
carets 7,7
menu 84
carets 7,7
menu 50
source-bytes # Two␊␊## Three
""")
    subprocess.run([sys.argv[1],"--headless-drive",steps],check=True,timeout=20,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(base)))
