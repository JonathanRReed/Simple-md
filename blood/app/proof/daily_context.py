"""Use native right-clicks and the app's private test pasteboard."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    picture=root/"Moon hill.png"
    shutil.copy(Path(__file__).resolve().parents[2]/"spikes/page/moon.png",picture)
    note=root/"note.md"
    peer=root/"peer.md"
    peer.write_text("# Across")
    raw="Harbor\n\n[Local](peer.md)\n\n![Hill](Moon%20hill.png)"
    note.write_text(raw)
    word=root/"word.md"
    word.write_text("Harbor")
    drop=root/"drop.md"
    drop.write_text("Harbor")
    text=root/"port.txt"
    text.write_text("Passenger")
    linked=root/"linked.md"
    linked.write_text("[![Hill](Moon%20hill.png)](peer.md)\n\n[Guide](port.txt)")
    steps=root/"steps"
    steps.write_text("\n".join([
        f"open {note}", "reader-idle", "at Local", "right 18", "table-board peer.md",
        "popup-check 18 1 Copy Link", "popup-check 199 1 Open Link", "popup-check 10 0 Copy",
        "popup-check 13 1 Select All", "popup-absent 57", "popup-absent 12",
        f"open {word}", "at Harbor", "menu 13", "right 19", "popup-check 10 1 Copy", "popup-check 19 1 Look Up",
        "clipboard-is lookup Harbor", "menu 108", "reader-idle", "inside-image", "right 200", f"table-board {picture.as_uri()}",
        "popup-check 200 1 Copy Image Address", "popup-check 201 1 Reveal in Finder", "popup-check 202 1 View Image",
        "right 201",f"clipboard-is reveal {picture}", "right 202", "picture Moon hill.png","key 27 0",
        "at Local","right 199","at Across","menu 30","at Harbor",
        "menu 51", "to 100 80", "right 0","popup-check 10 0 Copy","popup-check 57 0 Cut",
        "popup-check 12 1 Paste", "popup-check 162 1 Paste as Plain Text", "popup-check 13 1 Select All",
        "right 13", "carets 0,"+str(len(raw)), "right 10", "popup-check 57 1 Cut","popup-check 10 1 Copy",
        "table-board "+raw.replace("\n",";"),f"open {linked}", "reader-idle", "inside-image",
        "right 18","table-board peer.md","popup-check 202 1 View Image","popup-check 200 1 Copy Image Address",
        "inside-image", "right 198", f"shown {peer}", "at Across",
        f"open {linked}",f"shown {linked}","at Guide","right 198",f"shown {text}","at Passenger",
        f"open {drop}","menu 51","carets 0,0",f"drop {picture}","editor-value ![](Moon%20hill.png)Harbor",
        "cmd z","editor-value Harbor","cmd q","quit?"]))
    result=subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
        timeout=24,capture_output=True,text=True)
    if result.returncode: sys.exit(result.stderr)
    assert note.read_text()==raw and peer.read_text()=="# Across"
    assert word.read_text()==drop.read_text()=="Harbor" and text.read_text()=="Passenger"
print("Read, editor, local image and link menus passed")
