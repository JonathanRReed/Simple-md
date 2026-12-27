"""Compare the same generated article in HTML and on every PDF sheet."""
from html.parser import HTMLParser
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

assert os.environ["MAC_SLOT_HELD"]


class Body(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = []
        self.images = []
        self.article = False

    def handle_starttag(self, tag, attrs):
        if tag=="article":
            self.article = True
        if tag=="img":
            image = dict(attrs)
            assert image["src"].startswith("data:image/png;base64,")
            self.images.append(image["alt"])

    def handle_data(self, data):
        if self.article:
            self.words.append(data)


def compact(value):
    return "".join(value.split())


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp).resolve()
    note = base/"passage.md"
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/"profile"))

    def render(ext, theme="light"):
        dest = base/(note.stem+theme+"."+ext)
        subprocess.run([sys.argv[1],"--headless-render",note,dest,"--"+ext,"--theme",theme],
                       check=True,env=env,timeout=12,stdout=subprocess.DEVNULL)
        return dest

    rows = [f"Pier{i:03}" for i in range(110)]
    code = [f"line{i:03}" for i in range(100)]
    note.write_text("# Crossing\n\nMorning **tide**.\n\n|Station|Time|\n|---|---|\n"+
                    "".join(f"|{row}|Noon|\n" for row in rows)+
                    "\n```text\n"+"\n".join(code)+"\n```\n\nReturn.\n")
    body = Body()
    body.feed(render("html").read_text())
    expected = "CrossingMorningtide.StationTime"+"".join(r+"Noon" for r in rows)+"".join(code)+"Return."
    assert compact("".join(body.words)) == expected
    for mode in ("light","dark"):
        pdf = render("pdf",mode)
        raw = subprocess.check_output(["pdftotext","-raw",pdf,"-"]).decode()
        pages = raw.rstrip("\f").split("\f")
        assert len(pages)>3
        headers = []
        text = ""
        for number,page in enumerate(pages,1):
            first,_,rest = page.partition("\n")
            assert first.strip()==str(number)
            part = compact(rest)
            if "Pier" in part and number>1:
                # Repeated headers are outlines so copying the PDF does not duplicate them.
                header = subprocess.check_output(["pdftoppm","-f",str(number),"-singlefile","-r","72",
                                                  "-x","44","-y","58","-W","480","-H","20","-gray",pdf])
                headers.append(header.split(b"255\n",1)[1])
            text += part
        assert len(headers)>=2 and len(set(headers))==1 and min(headers[0])<150, [min(h) for h in headers]
        assert text==expected, (len(text),len(expected),text[:80])
        boxes = ET.fromstring(subprocess.check_output(["pdftotext","-bbox",pdf,"-"]))
        for sheet in boxes.findall(".//{*}page"):
            for word in sheet.findall(".//{*}word"):
                for axis,dim in (("x","width"),("y","height")):
                    assert 0 <= float(word.get(axis+"Min")) <= float(word.get(axis+"Max")) <= float(sheet.get(dim))
        raster = subprocess.check_output(["pdftoppm","-scale-to","320","-singlefile",pdf])
        if mode=="light":
            light = raster
            assert raster.count(b"\xff")>len(raster)*0.6
        else:
            assert raster==light
        print(mode,len(pages),"sheets, all words in order")
    for number,(meta,heading,want) in enumerate([
        ("title: North pier","","North pier"),
        ("title: North pier","# Ferry","Ferry"),
        ("title: false","",""),
    ]):
        note=base/f"title{number}.md"
        note.write_text(f"\ufeff---\n{meta}\nroute: PrivateField\n---\n\n{heading}\n\nMorning crossing")
        html=render("html").read_text()
        if number<2:
            assert "<title>North pier</title>" in html
        pdf=render("pdf")
        text=subprocess.check_output(["pdftotext","-raw",pdf,"-"]).decode()
        assert compact(text)==compact("1"+want+"Morning crossing"), text
    note = base/"pictures.md"
    for name,delta in [("limit",0),("large",1)]:
        path = base/(name+".png")
        shutil.copyfile("spikes/page/moon.png",path)
        with path.open("ab") as out:
            out.truncate(25*1024*1024+delta)
    note.write_text("![At limit](limit.png)\n\n![Too large](large.png)\n\n![Absent](absent.png)\n\nEnd")
    body = Body()
    body.feed(render("html").read_text())
    assert body.images==["At limit"], body.images
    assert "ToolargeAbsentEnd" in compact("".join(body.words))
    print("25 MiB boundary, unavailable image labels and following text passed")
