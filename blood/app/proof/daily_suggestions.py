"""Select a system spelling suggestion without teaching the personal dictionary."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"words.md"
    raw="A wrod here.\r\n\nqzxvvqzxvv"
    note.write_bytes(raw.encode())
    home=root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    steps=root/"steps"
    steps.write_text("\n".join([
        f"open {note}","menu 51","reader-idle","reader-idle",
        "source-at 3", "right 0", "popup-check 203 1 Add to Dictionary",
        "popup-pick word", "source-bytes A␠word␠here.␍␊␊qzxvvqzxvv",
        "menu 54","source-bytes A␠wrod␠here.␍␊␊qzxvvqzxvv","reader-idle","reader-idle",
        "source-at 16","right 0","popup-check 0 0 No Spelling Suggestions","popup-check 203 1 Add to Dictionary",
        "source-at 3","right 0","menu 13","type x","popup-pick word","source-bytes x","menu 54",
        "source-bytes A␠wrod␠here.␍␊␊qzxvvqzxvv","cmd q","quit?"]))
    result=subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),text=True,capture_output=True,timeout=24)
    if result.returncode: sys.exit(result.stderr)
    assert note.read_bytes()==raw.encode()
print("AppKit suggestions, empty results, undo and stale replacement passed")
