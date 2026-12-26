"""From blood in mac-slot, check the MDX examples and edits across tags."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
binary = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=Path("build").resolve()) as tmp:
    root = Path(tmp) / "session-proof"
    root.mkdir(mode=0o700)
    env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_HOME=tmp + "/settings")
    for name in ("a", "b", "d"):
        file = Path(f"pkg/page/examples/{name}.mdx")
        original = file.read_bytes()
        def render(kind):
            return subprocess.check_output([binary, "--headless-render", file, root/f"{name}.{kind}", "--"+kind],
                                           env=env, timeout=15)
        render("html")
        html = (root/f"{name}.html").read_text()
        assert html.count("<aside ") == html.count("</aside>") and "<script" not in html
        text = render("pdf").decode()
        assert (root/f"{name}.pdf").read_bytes().startswith(b"%PDF-")
        if name == "d":
            assert html.index("Install") < html.index("<pre>") < html.index("Sizes") < html.index("<table>")
            for word in ("Install", "brew install thing", "Sizes", "First text", "Second text", "required", "Old"):
                assert word in html and word in text, (word, text)
            assert "cols=" not in text and "items=" not in text and "Tabs.Tab" not in text
        assert file.read_bytes() == original
    print("HTML and PDF text, frame balance and source bytes passed")

    # Select the closing tag and the first character outside it, then delete.
    before = "<Note>abc"
    edge = "</Note>x"
    after = "\r\n\r\n<Tabs><Tab title='A'>yes</Tab><Tab title='B'>é</Tab></Tabs>\r\n"
    for mode in (51, 59, 84):
        for undo in (False, True):
            file = root / f"edit-{mode}-{undo}.mdx"
            file.write_bytes((before+edge+after).encode())
            steps = [f"open {file}", f"menu {mode}"] + ["key 63235 0"] * len(before)
            steps += ["key 63235 2"] * len(edge) + ["key 127 0"]
            if undo:
                steps.append("menu 54")
            path = root / "steps"
            path.write_text("\n".join(steps + ["menu 52", "menu 7", "quit?", ""]))
            subprocess.run([binary, "--headless-drive", path], env=env, check=True, timeout=15)
            assert file.read_bytes() == (before+(edge if undo else "")+after).encode(), (mode, undo, file.read_bytes())
    print("Source, Live and split selection, delete across closing tag, undo and saved bytes passed")
