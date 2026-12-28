"""Produce one record per page for a direct Mac and Linux comparison."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    home=root/"profile"
    home.mkdir()
    note=root/"Pier.md"
    target=root/"Pier.pdf"
    url="https://example.org/map"
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    labels=[f"Station{i:03}" for i in range(114)]
    raw="# Ferry\n\n[Map]("+url+")\n\n```text\n"+"\n".join(labels)+"\n```\n\n## Return\n\nHome."
    note.write_text(raw)
    for paper in ("letter","a4"):
        (home/"config").write_text(f"paper-size={paper}\n")
        target.unlink(missing_ok=True)
        subprocess.run([sys.argv[1],"export",note,"--format=pdf","-o",target],env=env,check=True,timeout=15)
        text=subprocess.check_output(["pdftotext","-raw",target,"-"],text=True)
        links=subprocess.check_output(["pdfinfo","-url",target],text=True)
        assert links.count(url)==1 and links.splitlines()[-1].split()[0]=="1",links
        pages=[]
        for index,part in enumerate(text.rstrip("\f").split("\f"),1):
            number,*words=part.split()
            assert number==str(index)
            pages.append(words)
        assert len(pages)>2 and sum(pages,[])==["Ferry","Map",*labels,"Return","Home."],pages
        assert note.read_text()==raw
        print(json.dumps({"paper":paper,"pages":pages,"url":url},sort_keys=True))
