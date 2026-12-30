"""Check CSS and the width of printed words in three fresh profiles."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder).resolve()
    note = root / "print.md"
    note.write_text("Waterfront ferry\n\n```\nWideCode\n```\n")
    widths = []
    for size in ("18", "18.5", "19"):
        profile = root / size
        profile.mkdir()
        env = dict(os.environ, HOME=str(profile), SIMPLEMD_BLOOD_HOME=str(profile),
                   SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        (profile / "config").write_text(
            f"reading-font-size={size}\ncontent-width=72.5\n"
            "code-font-size=13.5\ncode-content-width=67.25\n")
        for kind in ("html", "pdf"):
            output = profile / ("print." + kind)
            subprocess.run([exe, "--headless-render", note, output, "--" + kind],
                           env=env, check=True, timeout=10, stdout=subprocess.DEVNULL)
        html = (profile / "print.html").read_text()
        assert f"font:{size}px/" in html and "max-width:72.5ch" in html
        assert "font:13.5px/" in html and "max-width:67.25ch" in html
        xml = subprocess.check_output(["pdftotext", "-bbox", profile / "print.pdf", "-"])
        words = ET.fromstring(xml).findall(".//{*}word")
        first = next(w for w in words if w.text == "Waterfront")
        widths.append(float(first.attrib["xMax"]) - float(first.attrib["xMin"]))
    print("Waterfront widths in points", widths)
    assert widths[0] < widths[1] < widths[2]
