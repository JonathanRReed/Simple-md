"""Hold local-check replies across a real edit or tab change, and close the submission channel."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Lake.md"
    note.write_text("Lake [old](old.md)")
    peer=root/"Pier.md"
    peer.write_text("Pier")
    damaged=root/"Damage.md"
    damaged.write_bytes(b"Invalid \xff UTF-8")
    steps=root/"steps"
    def check(start,*actions):
        steps.write_text("\n".join([f"open {start}",*actions]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),timeout=12,capture_output=True,text=True)
        assert not run.returncode,(actions,run.stderr[-400:])
    from time import monotonic
    started=monotonic()
    check(note,"link-worker stall","notice-is Link check timed out.")
    assert 2.49 <= monotonic()-started < 4.9
    check(damaged,"link-state disabled")
    check(peer,"menu 98","link-state complete","picker-label No broken local links")
    check(note,"link-worker closed","notice-is Link check failed. The worker is unavailable.")
    check(peer,f"open {note}","link-worker switch","source-bytes Pier","menu 188","choices")
    check(note,"menu 51","writing-select 0 4","link-worker edit","source-bytes **Lake**␠[old](old.md)",
          "menu 54","source-bytes Lake␠[old](old.md)","menu 98","choices old.md")
    assert note.read_text()=="Lake [old](old.md)"
    print("Late result rejection, closed submission, encoding and complete states passed")
