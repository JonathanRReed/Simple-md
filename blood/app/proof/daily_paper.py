"""Check generated PDF sheets, without opening the printer or a window."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    note = root/"Route.md"
    pdf = root/"Route.pdf"
    graph = "```mermaid\ngraph LR\n  A[Start]-->B[End]\n```"
    body = "---\nsecret: hidden\n---\n\n# Route\n\n"+graph+"\n\nReturn."
    note.write_text(body)
    for paper, height in [("letter",792),("a4",841.89)]:
        (home/"config").write_text(f"paper-size = {paper}\n")
        for mode in ("light","dark"):
            if pdf.exists():
                pdf.unlink()
            subprocess.run([sys.argv[1],"--headless-render",note,pdf,"--pdf","--theme",mode],
                           check=True,env=env,capture_output=True,timeout=12)
            boxes = ElementTree.fromstring(subprocess.check_output(["pdftotext","-bbox",pdf,"-"]))
            pages = boxes.findall(".//{*}page")
            assert len(pages)==1 and abs(float(pages[0].get("height"))-height)<0.5
            words = [word.text for word in pages[0].findall(".//{*}word")]
            pixels = subprocess.check_output(["pdftoppm","-r","72","-singlefile",pdf])
            if "READING_PICTURES" in os.environ:
                out = Path(os.environ["READING_PICTURES"])
                out.mkdir(exist_ok=True,parents=True)
                subprocess.run(["pdftoppm","-r","105","-singlefile","-png",pdf,out/f"sheet-{paper}"],check=True)
            assert words==["Route","Return.","1"], words
            images = subprocess.check_output(["pdfimages","-list",pdf],text=True)
            assert sum(line.split()[2]=="image" for line in images.splitlines()[2:])==1,images
            if mode=="light":
                light=pixels
            else:
                assert pixels==light
        assert note.read_text()==body
    note.write_text("```mermaid\nunknown diagram\n```")
    pdf.unlink()
    subprocess.run([sys.argv[1],"--headless-render",note,pdf,"--pdf"],check=True,env=env,capture_output=True,timeout=12)
    text = subprocess.check_output(["pdftotext","-raw",pdf,"-"],text=True)
    assert "".join(text.split())=="1unknowndiagram", text
print("Diagrams print without controls. Unsupported syntax retains its source.")
