"""Run through tools/proofs APP reading.py with READING_PICTURES set to keep the frames."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as folder:
    base = Path(folder).resolve()
    out = Path(os.environ.get("READING_PICTURES", base))
    out.mkdir(exist_ok=True, parents=True)
    note = base/"Crossings.md"
    note.write_text("# Crossing times\n\n| Pier | Minutes |\n| --- | ---: |\n" +
                    "".join(f"| North {i} | {100-i} |\n" for i in range(100)))
    refs = base/"Harbor.md"
    refs.write_text("# Harbor\n\nThe ferry leaves from the north pier[^pier] at sunrise.\n\n"+
                    "The crossing takes fifteen minutes.\n\n"+
                    "[^pier]: The north pier is beside the old boathouse. Follow the path along the water.")
    steps = base/"steps"
    steps.write_text(f"""open {note}
resize {{720, 420}}
menu 36
shot {out}/search.png.page.png
frame-picture {out}/search.png
key 27 0
resize {{780, 600}}
scroll -1700
at-column 1
shot {out}/table.png.page.png
frame-picture {out}/table.png
open {refs}
key 9 0
note-is The north pier
shot {out}/note.png.page.png
frame-picture {out}/note.png
key 27 0
cmd ,
settings-fit
settings-picture {out}/settings.png
settings-toggle Less
settings-fit
settings-picture {out}/more.png
settings-toggle More
settings-fit
settings-picture {out}/closed.png
settings-key 124
section Appearance
settings-fit
settings-picture {out}/appearance.png
settings-key 124
section Text
settings-fit
settings-picture {out}/text.png
settings-key 124
section Editing
settings-fit
settings-picture {out}/editing.png
settings-key 124
section General
settings-fit
""")
    subprocess.run([sys.argv[1], "--window-drive", steps], check=True, timeout=12,
                   env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(base/"profile")))
    def height(name):
        return int.from_bytes((out/name).read_bytes()[20:24], "big")
    assert height("settings.png") == height("closed.png") < height("more.png")
