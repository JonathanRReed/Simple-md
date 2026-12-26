"""Headless, disposable directory. No clipboard or application window."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory(dir=Path("build").resolve()) as tmp:
    base = Path(tmp)
    folder = base / "project"
    folder.mkdir()
    (folder / "child").mkdir()
    (base / "outside.md").write_text("OUTSIDE_SENTINEL")
    (folder / "escape.md").symlink_to(base / "outside.md")
    (folder / "child" / "second.md").write_text("Nested **paragraph**.")
    (folder / "loop.mdx").write_text("import Again from './loop.mdx'\n\n<Again />")
    (folder / "big.md").write_text("TOO_BIG" * 25000)
    (folder / "first.mdx").write_text("import Second from './child/second.md'\n\n# Install locally\n\n<Second />")
    source = folder / "page.mdx"
    body = """import First from './first.mdx'
import Escape from './escape.md'
import Loop from './loop.mdx'
import Big from './big.md'
import Outside from './../outside.md'
export const year = 2026

# Growth in {year}

<First />

<Loop />

<Escape />

<Big />

<Outside />
"""
    source.write_text(body)
    for kind in ("html", "pdf"):
        out = base / ("out." + kind)
        data = subprocess.check_output([sys.argv[1], "--headless-render", source, out, "--"+kind], timeout=15)
        words = out.read_text() if kind == "html" else data.decode()
        for word in ("Growth in 2026", "Install locally", "Nested paragraph.", "Missing loop.mdx", "Missing escape.md", "Missing big.md"):
            assert word in words, (word, words[:2400])
        assert "OUTSIDE_SENTINEL" not in words and "TOO_BIG" not in words
        assert source.read_text() == body
    print("Local imports, cycle, size, parent path, symlink and original bytes passed")
