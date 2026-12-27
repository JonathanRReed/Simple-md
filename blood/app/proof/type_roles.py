"""Check all four modes with distinct code, writing and reading preferences."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as folder:
    base=Path(folder).resolve()
    note=base/"Ferry.md"
    note.write_text("Walk to the pier. "*60+"\n\n```swift\nlet time = 12\n```\n")
    profile=base/"profile"
    profile.mkdir()
    (profile/"config").write_text("""reading-font-family=Helvetica
reading-line-height=1.8
content-width=63
writing-font-family=Georgia
writing-font-size=20
writing-line-height=1.5
writing-content-width=44
source-wrap=true
source-line-numbers=true
code-font-family=Menlo
code-font-size=16
code-line-height=2
code-content-width=44
""")
    long=base/"Long.md"
    long.write_text("0"*400+"\n")
    code=base/"Code.md"
    code.write_text("Walk `WififiW` home.\n\n```js\nWififiW\n```\n\n    WififiW\n")
    steps=base/"steps"
    steps.write_text(f"""open {note}
reading-layout 5 180 63
menu 59
reading-layout 3 150 44
menu 51
source-layout 25.5 Menlo
menu 84
source-layout 25.5 Menlo
reading-layout 5 180 63
menu 187
in-read
reading-layout 5 180 63
open {code}
code-type read
menu 59
code-type live
open {long}
size 1800 650
menu 51
source-geometry wrapped
menu 84
source-geometry wrapped
size 900 650
source-geometry wrapped
menu 58
writing-select 400 400
source-geometry scrolled
menu 51
source-geometry scrolled
""")
    subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(base)),check=True,timeout=15)
