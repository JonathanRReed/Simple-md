"""Drive the focused headers through native key packets without a window."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Ferry.md"
    source="| Name | Count |\n| --- | --- |\n| M | 3 |\n| Z | 1 |\n| A | 2 |\n"
    note.write_text(source)
    steps=root/"steps"
    steps.write_text(f"""open {note}
key 9 0
shot {Path.cwd()}/build/table-focus.png
key 13 0
menu 86
say
key 32 0
menu 86
say
key 13 0
menu 86
say
""")
    result=subprocess.run([sys.argv[1],"--headless-drive",steps],text=True,capture_output=True,
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_EDIT_ONLY=tmp),timeout=8)
    assert result.returncode==0,result.stderr[-400:]
    copies=result.stderr.split("copied [")[1:]
    assert [copy.split("]")[0] for copy in copies]==["Name\tCount\nA\t2\nM\t3\nZ\t1",
        "Name\tCount\nZ\t1\nM\t3\nA\t2","Name\tCount\nM\t3\nZ\t1\nA\t2"],copies
    assert note.read_text()==source
    print("Enter and Space changed the displayed order without editing the note")
