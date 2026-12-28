"""Use the lines in the generated PDF to count both sides of paragraph breaks."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

assert os.getenv("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    profile=root/"profile"
    profile.mkdir()
    note=root/"Route.md"
    out=root/"Route.pdf"
    env=dict(os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    for paper in ("letter","a4"):
        (profile/"config").write_text(f"paper-size={paper}\n")
        for count in (61,81,121):
            words=[f"Pier{i:03}" for i in range(count)]
            note.write_text("## Crossing\n\n"+"  \n".join(words))
            if out.exists(): out.unlink()
            subprocess.run([sys.argv[1],"--headless-render",note,out,"--pdf"],env=env,capture_output=True,check=True,timeout=15)
            pages=ET.fromstring(subprocess.check_output(["pdftotext","-bbox",out,"-"])).findall(".//{*}page")
            rows=[[w.text for w in page.findall(".//{*}word") if w.text.startswith("Pier")] for page in pages]
            assert len(rows)>1 and min(map(len,rows))>=2 and sum(rows,[])==words,(count,rows)
            assert any(w.text=="Crossing" for w in pages[0].findall(".//{*}word"))
            print(paper,count,[len(r) for r in rows])
