"""Run from blood in mac-slot after mdx_fetch.py components."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ.get("MAC_SLOT_HELD")
binary = Path(sys.argv[1]).resolve()
root = Path("build/mdx").resolve()
rows = Path("pkg/page/mdx-components.tsv").read_text().splitlines()
files = [root / f"view-{i}.mdx" for i in range(len(rows))]
print("load", os.getloadavg(), "distinct", len({hashlib.sha256(f.read_bytes()).digest() for f in files}), flush=True)
results = root / "display.tsv"
results.unlink(missing_ok=True)
subprocess.run(["app/alone", "test", "-k", "page.MDX", "--engine", "native", "--release", "--timeout", "120"],
               env=dict(os.environ, MDX_SAMPLE=str(root)), check=True)
tested = passed = count = 0
scores = results.read_text().splitlines()
assert len(scores) == len(files)
for i, score in enumerate(scores):
    index, tags, bad = map(int, score.split())
    assert index == i
    if bad:
        print("failed", rows[i], bad)
    if tags:
        tested += 1
        passed += bad == 0
        count += tags
print(f"Layout checks passed on {passed}/{tested} pages with {count} named tags. {len(files)-tested} pages had none.", flush=True)

# The headless driver sends character events. Check saved bytes, including
# the text outside the edit, after a single undo and after completion.
for mode in (51, 59):
    for undo in (False, True):
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            work = Path(tmp) / "session-proof"
            work.mkdir(mode=0o700)
            path = work / "pair.mdx"
            suffix = "\r\n\r\nKeep é.\r\n".encode()
            path.write_bytes(suffix)
            commands = [f"open {path}", f"menu {mode}", "type <Callout", "type >"]
            if undo:
                commands.append("menu 54")
            script = work / "steps"
            script.write_text("\n".join(commands + ["menu 52", "say", "menu 7", "quit?", ""]))
            subprocess.run([binary, "--headless-drive", script], check=True, timeout=20,
                           env=dict(os.environ, SIMPLEMD_BLOOD_HOME=tmp + "/settings", SIMPLEMD_BLOOD_EDIT_ONLY=str(work)))
            assert path.read_bytes() == (b"<Callout" if undo else b"<Callout></Callout>") + suffix
print("Source and Live paired edit and single undo passed")
