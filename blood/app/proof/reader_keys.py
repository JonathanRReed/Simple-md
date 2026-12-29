"""Use a generated note and local pictures. No window or public clipboard."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
    base = Path(folder).resolve()/"session-proof"
    base.mkdir()
    for name in ["moon.png", "wave.svg"]:
        shutil.copy(root/"spikes/page"/name, base/name)
    note = base/"lake.md"
    note.write_text("# Lake\n\n[![Moon](moon.png)](#pier)\n\n![Wave](wave.svg)\n\n"+
                    "Across the lake.\n\n"*50+"## Pier\n\nWalk here.\n")
    refs = base/"notes.md"
    refs.write_text("# Harbor\n\nNorth[^harbor] and south[^other].\n\n"+
                    "Water.\n\n"*40+"[^harbor]: The **north** pier.\n\n[^other]: Ferry stop.\n")
    tasks = base/"tasks.md"
    tasks.write_bytes("- [ ] Parent\n  - [ ] Child\n  - [ ] Next\n".encode("utf-8"))
    stats = base/"stats.md"
    stats.write_bytes("One two three four.\n".encode("utf-8"))
    locked = base/"locked.md"
    locked.write_text("Still reading.\n")
    locked.chmod(0o444)
    steps = base/"steps"
    steps.write_text(f"""open {note}
size 900 640
scroll -30
say
key 13 4
picture moon.png
info-has 160 × 80    Moon
picture-zoom 0
to 450 320
click
picture-zoom 100
click
picture-zoom 0
key 49 0
picture-zoom 100
picture-pixels 160 80
key 95 0
picture-zoom 75
key 49 0
key 45 0
picture-zoom 75
key 45 0
picture-zoom 50
key 45 0
picture-zoom 25
key 49 0
key 61 0
picture-zoom 125
key 43 0
picture-zoom 150
key 61 0
picture-zoom 200
key 61 0
picture-zoom 300
key 61 0
picture-zoom 400
key 48 0
picture-zoom 0
key 63234 0
picture wave.svg
key 63235 0
picture moon.png
key 27 0
picture closed
say
key 13 0
picture closed
say
open {refs}
key 9 0
note-is The north pier.
key 27 0
note-is closed
key 9 0
key 9 0
note-is Ferry stop.
key 9 2
note-is The north pier.
key 13 0
note-is closed
say
open {note}
key 63273 0
menu 84
menu 49
picture moon.png
to 350 12
click
picture closed
open {locked}
at Still
click 2
in-read
open {stats}
menu 186
info-has 4 words · 19 characters
at One
drag three
reader-idle
info-has 3 words · 8 characters selected
open {tasks}
menu 51
carets 0,0
menu 187
in-read
menu 187
in-read
at Child
drag Next
menu 67
in-read
source-bytes - [ ] Parent␊  - [x] Child␊  - [ ] Next␊
at Next
click
menu 67
in-read
source-bytes - [ ] Parent␊  - [x] Child␊  - [x] Next␊
at Parent
click
menu 67
in-read
source-bytes - [x] Parent␊  - [x] Child␊  - [x] Next␊
""")
    result = subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(base/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(base)),capture_output=True,text=True,timeout=16)
    assert result.returncode==0, result.stderr
    places = [float(line.split("offset ")[1].split()[0]) for line in result.stderr.splitlines() if " offset " in line]
    assert len(places)==4 and places[0]>0 and places[0]==places[1] and min(places[2:])>500, places
    print("Reader keys passed",places)
