"""Inspect the real PDF independently of Cairo. No window or print queue."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"))
    note = root/"Trip.md"
    note.write_text("# Trip\n\n[Boat](https://example.org/map) · [Next](#finish)\n\n" +
                    "".join(f"Pier{i:03} at noon.\n\n" for i in range(65)) + "## Finish\n\nHome.")
    pages = []
    for theme in ("light", "dark"):
        path = root/(theme+".pdf")
        subprocess.run([sys.argv[1], "--headless-render", note, path, "--pdf", "--theme", theme],
                       env=env, check=True, timeout=12, stdout=subprocess.DEVNULL)
        with fitz.open(path) as pdf:
            assert len(pdf) >= 3
            assert pdf.get_toc() == [[1, "Trip", 1], [1, "Finish", len(pdf)]], pdf.get_toc()
            links = pdf[0].get_links()
            assert len(links) == 2, links
            assert links[0]["uri"] == "https://example.org/map" and links[0]["from"].intersects(pdf[0].search_for("Boat")[0])
            assert links[1]["page"] == len(pdf)-1 and links[1]["from"].intersects(pdf[0].search_for("Next")[0]), links
            words = [word[4] for page in pdf for word in page.get_text("words") if word[4].startswith("Pier")]
            assert words == [f"Pier{i:03}" for i in range(65)], words
            assert all(page.rect.contains(fitz.Rect(word[:4])) for page in pdf for word in page.get_text("words"))
            pages.append([page.get_pixmap().digest for page in pdf])
    assert pages[0] == pages[1]
    print("Both themes, every stop, outline, link bounds and internal destination passed")
