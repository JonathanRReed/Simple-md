"""Ask the HTML renderer for complete long blocks, including their final rows."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

assert os.getenv("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    env=dict(os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    for kind in ("ul","table"):
        labels=[f"Landing{i:05}" for i in range(20000)]
        source="".join("- "+s+"\n" for s in labels) if kind=="ul" else (
            "| Route | Day |\n| --- | --- |\n"+"".join(f"| {s} | Sun |\n" for s in labels))
        note=root/(kind+".md")
        out=root/(kind+".html")
        note.write_text(source)
        run=subprocess.run([sys.argv[1],"--headless-render",note,out,"--html"],env=env,capture_output=True,text=True,timeout=30)
        assert not run.returncode,run.stderr[-500:]
        data=out.read_text()
        assert len(re.findall("<"+kind+r"(?: |>)",data))==1 and data.count(f"</{kind}>")==1,kind
        assert re.findall(r"Landing\d+",data)==labels
        assert note.read_text()==source
        print(kind,"retained all entries.")
