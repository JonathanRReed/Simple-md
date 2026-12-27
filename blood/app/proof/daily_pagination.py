"""Inspect PDF image bounds, wrapping, underlines and row breaks in both paper sizes."""
from pathlib import Path
import os
import re
import struct
import subprocess
import sys
import tempfile
import zlib
import xml.etree.ElementTree as ET

assert os.environ["MAC_SLOT_HELD"]


def rectangle(w, h):
    def chunk(name, data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+
            chunk(b"IDAT",zlib.compress((b"\0"+b"\x20\x20\x20"*w)*h))+chunk(b"IEND",b""))


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    note = root/"Case.md"
    pdf = root/"Case.pdf"

    def render(body):
        note.write_text(body)
        if pdf.exists():
            pdf.unlink()
        subprocess.run([sys.argv[1],"--headless-render",note,pdf,"--pdf"],env=env,capture_output=True,
                       check=True,timeout=15)
        assert note.read_text()==body
        return ET.fromstring(subprocess.check_output(["pdftotext","-bbox",pdf,"-"])).findall(".//{*}page")

    def scan(sheet=1):
        data = subprocess.check_output(["pdftoppm","-r","144","-f",str(sheet),"-singlefile","-gray",pdf])
        _,dims,_,image = data.split(b"\n",3)
        w,h = map(int,dims.split())
        assert len(image)==w*h
        return [image[i:i+w] for i in range(0,len(image),w)]

    (home/"config").write_text("paper-size=letter\n")
    lines = [f"Line{i}" for i in range(40)]
    pages = render("```text\n"+"\n".join(lines)+"\n```")
    by_page = [[w.text for w in page.findall(".//{*}word") if w.text.startswith("Line")] for page in pages]
    assert by_page == [lines[:38],lines[38:]], by_page

    for paper,limit,width in [("letter",9.8,612),("a4",10.49,595.28)]:
        (home/"config").write_text(f"paper-size={paper}\n")
        for w,h in [(180,3000),(3000,160)]:
            (root/"box.png").write_bytes(rectangle(w,h))
            pages=render("![Rectangle](box.png)")
            assert len(pages)==1
            bitmap = scan()
            rows = [i for i,row in enumerate(bitmap) if row.count(32)>10]
            assert rows and rows==list(range(rows[0],rows[-1]+1)), (paper,rows[:2])
            width_px = max(row.count(32) for row in bitmap)
            assert width_px<=(width-86.4)*2+2 and len(rows)<=limit*144+2, (paper,width_px,len(rows))
            assert abs(width_px/len(rows)-w/h)<max(0.01,w/h*0.04)
            print(paper,w,h,"printed at",width_px,len(rows),flush=True)

        pages=render("---\nprivate: Hidden\n---\n\n# North\n\n[Harbor](https://example.test)\n")
        words = pages[0].findall(".//{*}word")
        assert sorted(w.text for w in words)==["1","Harbor","North"]
        link = next(word for word in words if word.text=="Harbor")
        x1,x2,y1,y2 = [round(float(link.get(k))*2) for k in ("xMin","xMax","yMin","yMax")]
        stripe = max(sum(px<215 for px in row[x1:x2]) for row in scan()[(y1+y2)//2:y2+5])
        assert stripe>=0.9*(x2-x1),(paper,stripe,x1,x2)

        labels = [f"Cell{i:03}" for i in range(90)]
        code = [f"code{i:03}" for i in range(180)]
        rows = ["| "+word+" | "+"long text "*20+f"End{i:03} |" for i,word in enumerate(labels)]
        doc = "| Station | Description |\n|---|---|\n"+"\n".join(rows)+"\n\n## Code\n\n```txt\n"+" ".join(code)+"\n```"
        pages = render(doc)
        locations = {}
        for i, page in enumerate(pages):
            for word in page.findall(".//{*}word"):
                if word.text in labels or word.text in code or re.fullmatch(r"End\d+|Code",word.text):
                    assert word.text not in locations
                    locations[word.text] = (i,float(word.get("yMin")))
                    assert float(word.get("xMax")) <= width-42
        assert len({locations[label][0] for label in labels})>1
        for i, label in enumerate(labels):
            last = locations[f"End{i:03}"]
            assert locations[label][0]==last[0] and last[1]>locations[label][1]
        assert locations["Code"][0]==locations["code000"][0]
        assert len({locations[word] for word in code})>2
        print(paper,"wrapped rows and code passed")
